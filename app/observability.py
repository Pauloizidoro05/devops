import json, logging, time, uuid
from datetime import datetime, timezone
from fastapi import Request
from prometheus_client import Counter, Histogram
REQUEST_COUNT=Counter('taskflow_http_requests_total','Total de requisições HTTP',['method','endpoint','http_status'])
REQUEST_LATENCY=Histogram('taskflow_http_request_duration_seconds','Duração das requisições HTTP',['method','endpoint'])
class JsonFormatter(logging.Formatter):
 def format(self, record):
  data={'timestamp':datetime.now(timezone.utc).isoformat(),'level':record.levelname,'message':record.getMessage(),'logger':record.name}
  if hasattr(record,'request_id'): data['request_id']=record.request_id
  if record.exc_info: data['exception']=self.formatException(record.exc_info)
  return json.dumps(data,ensure_ascii=False)
logger=logging.getLogger('taskflow')
if not logger.handlers:
 h=logging.StreamHandler(); h.setFormatter(JsonFormatter()); logger.addHandler(h); logger.setLevel(logging.INFO); logger.propagate=False
async def observe_request(request:Request,call_next):
 rid=request.headers.get('X-Request-ID',str(uuid.uuid4())); start=time.perf_counter(); code=500
 try:
  response=await call_next(request); code=response.status_code; response.headers['X-Request-ID']=rid; return response
 except Exception:
  logger.exception('Falha não tratada',extra={'request_id':rid}); raise
 finally:
  duration=time.perf_counter()-start; route=request.scope.get('route'); endpoint=getattr(route,'path',request.url.path)
  if endpoint!='/metrics':
   REQUEST_COUNT.labels(request.method,endpoint,str(code)).inc(); REQUEST_LATENCY.labels(request.method,endpoint).observe(duration)
   logger.info('%s %s status=%s duration_ms=%.2f',request.method,endpoint,code,duration*1000,extra={'request_id':rid})
