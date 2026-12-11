# FastAPI는 파이썬에서 API 서버를 빠르게 만들어 주는 프레임워크
import os
from fastapi import FastAPI, HTTPException
from starlette.responses import FileResponse

# 서버 하나를 대표하는 앱 객체
app = FastAPI()


@app.get("/")
def root():
    return "이것은 카피바라 서버입니다."


@app.get("/hello")
def hello():
    return {'message': '안녕하세요'}


@app.get("/image/pizza")
def pizza():
    return FileResponse('images/pizza.png')


@app.get("/image/{name}")
def cat(name: str):
    """name에 따라 이미지를 제공합니다"""
    if os.path.exists(f"images/{name}.png"):
        return FileResponse(f'images/{name}.png')
    else:
        raise HTTPException(status_code=404, detail="고른 이미지가 없습니다.")


@app.get("/tables/attendance_reward")
def attendance_reward():
    return FileResponse('tables/AttendanceRewardTable.csv', media_type='text/csv')


@app.get("/calculate/add")
def add(number1: int, number2: int):
    return {f"result: {number1 + number2}"}


@app.get("/calculate/sub")
def sub(number1: int, number2: int):
    return {f"result: {number1 - number2}"}


@app.get("/calculate/mul")
def mul(number1: int, number2: int):
    return {f"result: {number1 * number2}"}


@app.get("/calculate/div")
def div(number1: int, number2: int):
    if number2 == 0:
        raise HTTPException(status_code=400, detail="0으로 나눌 수 없습니다.")
    return {f"result: {number1 / number2}"}
