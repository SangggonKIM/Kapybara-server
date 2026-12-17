# FastAPI는 파이썬에서 API 서버를 빠르게 만들어 주는 프레임워크
import csv
import os
import secrets
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer
from starlette.responses import FileResponse
from pydantic import BaseModel

# 서버 하나를 대표하는 앱 객체
app = FastAPI()

accounts = {}

# 플레이어 데이터
players = {}

# 토큰(=열쇠) -> (로그인 성공하면) 내가 누구인지 신분을 증명할 수 있도록 서버가 발급 해주는 문자열
tokens = {}

# HTTP(S) Request에서 헤더에 있는 "Bearer"를 의미
bearer_scheme = HTTPBearer()

# 토큰을 검사해서 누구 이메일인지 알아내는 함수
def get_current_user(credentials=Depends(bearer_scheme)):
    if credentials is None or credentials.credentials not in tokens:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    # 있다면? 누구 이메일인지 반환
    return {"email": tokens[credentials.credentials]}



@app.get("/player")
def get_player(user=Depends(get_current_user)):
    return players.get(user["email"], {})

@app.post("/player")
def save_player(player_data: dict, user=Depends(get_current_user)):
    players[user["email"]] = player_data
    return player_data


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

    # 시크릿 모듈을 이용해서 어려운 16글자 토큰을 만든다.
    token = secrets.token_hex(16)
    tokens[token] = body.email # 누구의 것인지 저장

    return {"email": body.email, "access_token": token}


@app.post("/auth/login")
def login(body: AccountRequest):
    # 가입되지 않은 이메일은 404로 돌려준다.
    if body.email not in accounts:
        raise HTTPException(status_code=404, detail="가입되지 않은 이메일입니다.")

    # 비밀번호가 틀리면 401로 돌려준다.
    if accounts[body.email] != body.password:
        raise HTTPException(status_code=401, detail="비밀번호가 올바르지 않습니다.")

    # 시크릿 모듈을 이용해서 어려운 16글자 토큰을 만든다.
    token = secrets.token_hex(16)
    tokens[token] = body.email # 누구의 것인지 저장

    return {"email": body.email, "access_token": token}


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
