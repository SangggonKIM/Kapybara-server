# FastAPI는 파이썬에서 API 서버를 빠르게 만들어 주는 프레임워크
import csv
import os

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer
from pydantic_settings import BaseSettings, SettingsConfigDict
from starlette.responses import FileResponse
from pydantic import BaseModel
from supabase_auth.errors import AuthApiError, AuthError

# 서버 하나를 대표하는 앱 객체
app = FastAPI()

# HTTP(S) Request에서 헤더에 있는 "Bearer"를 의미
bearer_scheme = HTTPBearer()


# .env 파일 읽어오기
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    supabase_url: str
    supabase_publishable_key: str

settings = Settings()

from supabase import create_client

# 수파베이스 연결
def make_supabase_client():
    return create_client(
        settings.supabase_url,
        settings.supabase_publishable_key
    )

# 토큰을 검사해서 누구 이메일인지 알아내는 함수
def get_current_user(credentials=Depends(bearer_scheme)):
    # 요청 헤더에 토큰이 없거나.. 우리가 준 토큰이 아니라면 401 에러
    if credentials is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    # 수파베이스에 토큰을 보내서 진짜 로그인한 사용자인지 확인한다.
    client = make_supabase_client()

    try:
        response = client.auth.get_user(credentials.credentials)
    except AuthError as error:
        # 위조되었거나 만료된 토큰이면 401로 돌려준다.
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    if response is None or response.user is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")

    # 있다면? 누구인지 사용자 ID와, 테이블 접근에 쓸 토큰을 반환
    return {"user_id": response.user.id, "token": credentials.credentials}


# 로그인한 사용자의 권한으로 테이블에 접근하는 수파베이스 클라이언트
# (토큰을 실어 보내야 RLS 정책에서 auth.uid()로 사용자를 알 수 있다.)
def make_user_supabase_client(token: str):
    client = make_supabase_client()
    client.postgrest.auth(token)
    return client



@app.get("/player")
def get_player(user=Depends(get_current_user)):
    # 수파베이스 연결 (로그인한 사용자 권한)
    client = make_user_supabase_client(user["token"])

    result = (client.table("player_data")   # 해당 테이블에서
    .select("data")                         # 해당 컬럼의 데이터를 선택
    .eq("user_id", user["user_id"]) # 유저 ID가 같은것만
    .execute())

    if not result.data:
        return {}

    return result.data[0]["data"]

@app.post("/player")
def save_player(player_data: dict, user=Depends(get_current_user)):
    # 수파베이스 연결 (로그인한 사용자 권한)
    client = make_user_supabase_client(user["token"])

    # upsert vs update와의 차이점: 넘겨주지 않은 데이터는 null이 아니라 기존것을 쓴다.
    client.table("player_data").upsert({
        "user_id": user["user_id"],
        "data": player_data,
    },
        on_conflict="user_id",

    ).execute()

    return player_data


# 회원가입 또는 로그인 요청 POST 데이터
class AccountRequest(BaseModel):
    email: str
    password: str


# GET /auth/register?email=capy@dev.com&password=1234qwer!
@app.post("/auth/register")
def register(body: AccountRequest):
    # 수파베이스 연결
    client = make_supabase_client()

    try:
        result = client.auth.sign_up({
            "email": body.email,
            "password": body.password
        })
    except AuthApiError as error:
        # 중복된 계정이면 에러코드 400과 이유를 반환한다.
        if error.code == "user_already_exists":
            raise HTTPException(status_code=400, detail="이미 가입된 이메일입니다.")
        raise

    # 이메일 인증을 켜두면 가입 직후에는 세션이 없으므로 토큰 없이 돌려준다.
    if result.session is None:
        return {"email": body.email, "access_token": None}

    return {"email": body.email, "access_token": result.session.access_token}


@app.post("/auth/login")
def login(body: AccountRequest):
    # 수파베이스 연결
    client = make_supabase_client()

    try:
        result = client.auth.sign_in_with_password({
            "email": body.email,
            "password": body.password
        })
    except AuthApiError as error:
            raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 올바르지 않습니다.")

    return {"email": body.email, "access_token": result.session.access_token}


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
