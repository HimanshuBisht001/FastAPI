from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated,Literal, Optional
import json

app = FastAPI()

class Patient(BaseModel):
    id : Annotated[str, Field(..., description="Id of the Patient", examples=['P001'])]
    name: Annotated[str, Field(..., description="Name of the Patient")]
    city: Annotated[str, Field(..., description="City where Patient belong")]
    age: Annotated[int, Field(gt=0, lt=120, description="Age of the Patient")]
    gender: Annotated[Literal['male','female','others'],Field(..., description='Gender of Patient')]
    height: Annotated[float,Field(...,gt=0)]
    weight: Annotated[float,Field(...,gt=0)]
    

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight/(self.height**2),2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'normal'
        elif self.bmi < 30:
            return 'normal'
        else:
            return 'Obese'

class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(gt=0, lt=120, default=None)]
    gender: Annotated[Optional[Literal['male','female','other']], Field(default=None)]
    height: Annotated[Optional[float],Field(default=None, gt=0)]
    weight: Annotated[Optional[float],Field(default=None, gt=0)]


def load_data():
    with open('patients.json', 'r') as file:
       data =  json.load(file)
    return data

def save_data(data):
    with open('patients.json','w') as file:
        json.dump(data,file)

@app.get("/")
def hello():
    return {'message':'Patient Management System API'}

@app.get("/about")
def about():
    return {'message':'A fully functional API to manage your patient records'}

@app.get("/view")
def view():
    data = load_data()
    return data

@app.get('/patient/{patient_id}')
def view_patient(patient_id:str = Path(...,description="Id of the patient in DB",example='P001')):
    # load the data
    data = load_data()
    
    if patient_id in data:
        return data[patient_id]
    else:
        raise HTTPException(status_code=404,detail='Patient not found')
    
@app.get('/sort')
def sort_patient(sort_by: str = Query(..., description='Sort on the basis of height, weight or bmi'), order: str = Query('asc', description='sort in asc or desc order')):
    
    valid_fields = ['height','weight','bmi']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid fields Select from {valid_fields}')
    
    if order not in ['asc','desc']:
        raise HTTPException(status_code=400, detail='Invalid order select between asc or desc')
    
    data = load_data()

    sort_order = True if order=='desc' else False

    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse=True)

    return sorted_data

@app.post("/create")
def create_patient(patient: Patient):

    # load existing data
    data = load_data()

    # check if the patient already exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')

    # new patient add to database
    data[patient.id] = patient.model_dump(exclude=['id']) # converting pydantic object to dict and adding to data

    # save into json file
    save_data(data)

    # return repose to client
    return JSONResponse(status_code=201, content={'message':'Patient Created successfully'})

@app.put('/edit/{patient_id}')
def update_patient(patient_id: str,patient_update: PatientUpdate):
    
    # load data
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    existing_info = data[patient_id]

    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_info[key] = value
    
    existing_info['id'] = patient_id

    patient_pydantic_obj = Patient(**existing_info)

    existing_info = patient_pydantic_obj.model_dump(exclude=['id'])

    data[patient_id] = existing_info

    # save data
    save_data(data)

    return JSONResponse(status_code=200, content={'message':'Patient Updated'})

@app.delete("/delete/{patient_id}")
def delete_patient(patient_id: str):

    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='No Patient Record with this ID')
    
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={'message':'Patient record deleted'})