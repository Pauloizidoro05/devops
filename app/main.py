from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from prometheus_fastapi_instrumentator import Instrumentator
from app import crud, schemas, models
from app.database import engine, get_db, Base
from app.observability import observe_request
Base.metadata.create_all(bind=engine)
app=FastAPI(title='TaskFlow API',description='API de gerenciamento de tarefas - Projeto DevOps CEUB',version='0.2.0')
app.middleware('http')(observe_request)
Instrumentator().instrument(app).expose(app,endpoint='/metrics',include_in_schema=True)
@app.get('/health',tags=['infra'])
def health_check(): return {'status':'ok'}
@app.post('/tasks',response_model=schemas.TaskOut,status_code=status.HTTP_201_CREATED,tags=['tasks'])
def create_task(task:schemas.TaskCreate,db:Session=Depends(get_db)): return crud.create_task(db,task)
@app.get('/tasks',response_model=list[schemas.TaskOut],tags=['tasks'])
def list_tasks(skip:int=0,limit:int=100,db:Session=Depends(get_db)): return crud.list_tasks(db,skip=skip,limit=limit)
@app.get('/tasks/{task_id}',response_model=schemas.TaskOut,tags=['tasks'])
def get_task(task_id:int,db:Session=Depends(get_db)):
 item=crud.get_task(db,task_id)
 if item is None: raise HTTPException(status_code=404,detail='Tarefa não encontrada')
 return item
@app.patch('/tasks/{task_id}',response_model=schemas.TaskOut,tags=['tasks'])
def update_task(task_id:int,task_update:schemas.TaskUpdate,db:Session=Depends(get_db)):
 item=crud.update_task(db,task_id,task_update)
 if item is None: raise HTTPException(status_code=404,detail='Tarefa não encontrada')
 return item
@app.delete('/tasks/{task_id}',status_code=status.HTTP_204_NO_CONTENT,tags=['tasks'])
def delete_task(task_id:int,db:Session=Depends(get_db)):
 if not crud.delete_task(db,task_id): raise HTTPException(status_code=404,detail='Tarefa não encontrada')
 return None
