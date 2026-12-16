# FastAPI는 파이썬에서 API 서버를 빠르게 만들어 주는 프레임워크
import csv
import os
from fastapi import FastAPI, HTTPException
from starlette.responses import FileResponse
from pydantic import BaseModel

accounts = {}

# 플레이어 데이터
player = {}

# 서버 하나를 대표하는 앱 객체
app = FastAPI()

@app.get("/player")
def get_currency():
    return player

@app.post("/player")
def save_currency(player_data: dict):
    player.clear()
    player.update(player_data)
    return player

# 회원가입 또는 로그인 요청 POST 데이터
class AccountRequest(BaseModel):
    email: str
    password: str


# GET /auth/register?email=capy@dev.com&password=1234qwer!
@app.post("/auth/register")
def register(body: AccountRequest):
    if body.email in accounts:
        raise HTTPException(status_code=400, detail="이미 가입된 이메일입니다.")
    accounts[body.email] = body.password
    return {"result": True}


@app.post("/auth/login")
def login(body: AccountRequest):
    # 가입되지 않은 이메일은 404로 돌려준다.
    if body.email not in accounts:
        raise HTTPException(status_code=404, detail="가입되지 않은 이메일입니다.")

    # 비밀번호가 틀리면 401로 돌려준다.
    if accounts[body.email] != body.password:
        raise HTTPException(status_code=401, detail="비밀번호가 올바르지 않습니다.")

    return {"email": body.email}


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
    rewards = []
    with open('tables/AttendanceRewardTable.csv') as file:
        for row in csv.DictReader(file):
            rewards.append({
                "day": int(row["day"]),
                "type": row["type"],
                "amount": int(row["amount"])
            })

    return {"data": rewards}


@app.get("/tables/roulette_reward")
def roulette_reward():
    rewards = []
    with open('tables/RouletteTable.csv') as file:
        for row in csv.DictReader(file):
            rewards.append({
                "number": int(row["number"]),
                "type": row["type"],
                "amount": int(row["amount"]),
                "weight": int(row["weight"])
            })

    return {"data": rewards}


@app.get("/calculate/add")
def add(number1: int, number2: int):
    return {f"result": number1 + number2}


@app.get("/calculate/sub")
def sub(number1: int, number2: int):
    return {f"result": number1 - number2}


@app.get("/calculate/mul")
def mul(number1: int, number2: int):
    return {f"result": number1 * number2}


@app.get("/calculate/div")
def div(number1: int, number2: int):
    if number2 == 0:
        raise HTTPException(status_code=400, detail="0으로 나눌 수 없습니다.")
    return {f"result": number1 / number2}
