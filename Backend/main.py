from fastapi import FastAPI, HTTPException,Header,Body
from fastapi.middleware.cors import CORSMiddleware
import functions
from pydantic import BaseModel, Field
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)

class CandidateCreate(BaseModel):
    roll_no: str
    name: str
    position: str
    manifesto: str


class UserRegister(BaseModel):
    username: str
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class VoteCreate(BaseModel):
    voter_roll: str
    candidate_id: int


@app.get("/")
def hello():
    return {"message": "Hello World"}

# E1 - get - candidates with position and approved people only

@app.get("/candidates")
def get_candidates(position: str = None, approved_only: bool = False,):
    allowed_positions = ["class_rep","sports_secretary","cultural_secretary","tech_secretary"]
    if position is not None and position not in allowed_positions:
        raise HTTPException(status_code=400, detail="Invalid position")
    return functions.get_all_candidates(position=position, approved_only=approved_only)

# E2 - get - candidate by id

@app.get("/candidates/{candidate_id}")     
def get_candidate(candidate_id: int):
    candidate = functions.get_candidate_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate

# E3 - post - add candidates
@app.post("/candidates")
def add_candidate(roll_no: str, name: str, position: str, manifesto: str,token:str = Header(None)):
    username = functions.verify_token(token=token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token")     
    allowed_positions = ["class_rep","sports_secretary","cultural_secretary","tech_secretary"]
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400, detail="Nominations are not currently open")
    if position not in allowed_positions:
        raise HTTPException(status_code=400, detail="Invalid position")
    return functions.nominate_candidate(roll_no=roll_no, name=name, position=position, manifesto=manifesto)

# E4 - PATCH - approve a candidate nomination
@app.patch("/candidates/{candidate_id}/approve")   
def approve_candidate(candidate_id: int,token:str = Header(None)):
    username = functions.verify_token(token=token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token") 
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400, detail="Nominations are not currently open")
    candidate = functions.get_candidate_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate is not found")
    if candidate["status"] != "nominated":
        raise HTTPException(status_code=400, detail="Candidate is not nominated")
    if candidate["status"] == "approved":
        raise HTTPException(status_code=400, detail="Candidate is already approved")
    response = functions.approve_candidate(candidate_id=candidate_id)
    if response is None:
        raise HTTPException(status_code=400, detail="Candidate is already approved")
    return response

# E5 - PATCH - withdraw a candidate nomination
@app.patch("/candidates/withdraw/{roll_no}")
def withdraw_candidate(roll_no: str, token: str = Header(None)):
    username = functions.verify_token(token=token)
    if not username:
        raise HTTPException(status_code=401,detail="Invalid token")
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400,detail="Withdrawals are not currently open")
    response = functions.withdraw_candidate(roll_no=roll_no)
    if response is None:
        raise HTTPException(status_code=400,detail="Candidate not found or cannot be withdrawn")
    return response


# E6 - GET - the current election phase
@app.get("/election/phase")
def get_current_phase():
    return {"phase": functions.get_current_phase()}


# E7 - PATCH - move to the next election phase
@app.patch("/election/phase/next")
def move_to_next_phase(token: str = Header(None)):
    username = functions.verify_token(token=token)
    if not username:
        raise HTTPException(status_code=401,detail="Invalid token")
    current_phase = functions.move_to_next_phase()
    if current_phase is None:
        raise HTTPException(status_code=400,detail="Invalid election phase")
    return {"message": "Election phase updated successfully","current_phase": current_phase}


# E8 - POST - cast a vote
@app.post("/votes")
def cast_vote(voter_roll:str, candidate_id:int):
    phase = functions.get_current_phase()
    if phase != "voting":
        raise HTTPException(status_code=400, detail="Voting is not currently open")
    candidate = functions.get_candidate_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if candidate["status"] != "approved":
        raise HTTPException(status_code=400, detail="Candidate is not approved")       
    response = functions.cast_vote(voter_roll=voter_roll, candidate_id=candidate_id)
    if response is None:
        raise HTTPException(status_code=400, detail="Vote casting rejected ")
    return response


# E9 - GET - get the positions alredy voted by a voter
@app.get("/votes/{voter_roll}")
def get_positions_voted(voter_roll:str):
    phase = functions.get_current_phase()
    if phase != "voting":
        raise HTTPException(status_code=400, detail="Voting is not currently open")
    return functions.get_student_votes(voter_roll=voter_roll)


# E10 - GET - get the results of the election
@app.get("/results")
def get_results():
    phase = functions.get_current_phase()
    if phase != "closed":
        raise HTTPException(status_code=403, detail="Election is not closed yet")
    return functions.get_results()




# --------------- AUTHENTICATION ENDPOINTS ---------------
@app.post("/register", status_code=201)
def register_user(username: str = Body(), password: str = Body()):
    if not functions.register_user(username=username, password=password):
        raise HTTPException(status_code=400, detail="User already exists")
    return {"message": "User registered successfully"}


@app.post("/login")
def login(username: str = Body(), password: str = Body()):
    tokens = functions.verify_login(username=username, password=password)
    if not tokens:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return tokens


@app.post("/refresh")
def refresh(refresh_token: str = Header(None)):
    # Make sure verify_token in functions.py uses token_type="refresh"
    username = functions.verify_token(token=refresh_token, token_type="refresh")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    access_token = functions.create_token(username=username, token_type="access")
    return {"access_token": access_token} 