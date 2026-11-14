from fastapi import FastAPI, HTTPException,Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import  functions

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


class RegisterData(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LoginData(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class CandidateData(BaseModel):
    roll_no: str = Field(min_length=1)
    name: str = Field(min_length=1)
    position: str = Field(min_length=1)
    manifesto: str = Field(min_length=1)


class VoteData(BaseModel):
    voter_roll: str = Field(min_length=1)
    candidate_id: int = Field(gt=0)



@app.get("/")
def hello():
    return {"message": "Hello World"}



# --------------- AUTHENTICATION ENDPOINTS ---------------
@app.post("/register")
def register_user(data: RegisterData):
    if not functions.register_user(username=data.username, password=data.password):
        raise HTTPException(status_code=400, detail="User already exists")
    return {"message": "User registered successfully"}


@app.post("/login")
def login(data: LoginData):
    tokens = functions.verify_login(username=data.username, password=data.password)
    if not tokens:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return tokens


@app.post("/refresh")
def refresh(refresh_token: str = Header(None)):
    # Make sure verify_token in functions.py uses token_type="refresh"
    payload = functions.verify_token(token=refresh_token, token_type="refresh")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    access_token = functions.create_token(username=payload["username"],token_type="access")
    return {"access_token": access_token}

# E1 - get - candidates with position and approved people only

@app.get("/Candidates")
def get_candidates(position: str = None, approved_only: bool = False,token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    allowed_positions = ["class_rep","sports_secretary","cultural_secretary","tech_secretary"]
    if position is not None and position not in allowed_positions:
        raise HTTPException(status_code=422, detail="Invalid position")
    return functions.get_all_candidates(position=position, approved_only=approved_only)


# E2 - get - candidate by id

@app.get("/Candidates/{candidate_id}")     
def get_candidate(candidate_id,token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    candidate = functions.get_candidate_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


# E3 - post - add candidates

@app.post("/Candidates")
def add_candidate(data: CandidateData,token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can nominate candidates")
    if data.roll_no != payload["username"]:
        raise HTTPException(status_code=403, detail="You can only nominate yourself")
    allowed_positions = ["class_rep","sports_secretary","cultural_secretary","tech_secretary"]
    if data.position not in allowed_positions:
        raise HTTPException(status_code=422, detail="Invalid position")
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400, detail="Nominations are not currently open")
    return functions.nominate_candidate(roll_no=data.roll_no, name=data.name, position=data.position, manifesto=data.manifesto)


# E4 - PATCH - approve a candidate nomination

@app.patch("/Candidates/{candidate_id}/approve")   
def approve_candidate(candidate_id,token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "election_commission":
        raise HTTPException(status_code=403,detail="Only Election Commission can approve candidates")
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400, detail="Nominations are not currently open")
    candidate = functions.get_candidate_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if candidate["status"] == "approved":
            raise HTTPException(status_code=400, detail="Candidate is already approved")
    if candidate["status"] != "nominated":
            raise HTTPException(status_code=400, detail="Candidate is not nominated")
    return functions.approve_candidate(candidate_id=candidate_id)


# E5 - PATCH - withdraw a candidate nomination

@app.patch("/Candidates/{candidate_id}/withdraw")
def withdraw_candidate(data: VoteData, token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can withdraw nominations")
    phase = functions.get_current_phase()
    if phase != "nomination":
        raise HTTPException(status_code=400, detail="Nominations are not currently open")
    candidate = functions.get_candidate_by_id(data.candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if candidate["roll_no"] != payload["username"]:
        raise HTTPException(status_code=403, detail="You are not authorized to withdraw this candidate")
    if candidate["status"] not in ["approved", "nominated"]:
        raise HTTPException(status_code=400, detail="Candidate cannot be withdrawn")

    return functions.withdraw_candidate(candidate_id=data.candidate_id,roll_no=payload["username"])

# E6 - GET - the current election phase

@app.get("/Election/phase")
def get_election_phase(token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return functions.get_current_phase()


# E7 - PATCH - move to the next election phase

@app.patch("/Election/phase/next")
def move_to_next_phase(token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "election_commission":
        raise HTTPException(status_code=403,detail="Only Election Commission can change election phases")
    return functions.move_to_next_phase()



# E8 - POST - cast a vote

@app.post("/Votes")
def cast_vote(data: VoteData,token: str = Header(None)):   
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can vote")
    voter_roll = payload["username"]
    phase = functions.get_current_phase()
    if phase != "voting":
        raise HTTPException(status_code=400, detail="Voting is not currently open")
    candidate = functions.get_candidate_by_id(data.candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")  
    if candidate["status"] != "approved":
        raise HTTPException(status_code=400, detail="Candidate is not approved")
    positions = functions.get_student_votes(voter_roll)
    if candidate["position"] in positions:
        raise HTTPException(status_code=400, detail="You have already voted for this position")
    return functions.cast_vote(voter_roll=voter_roll, candidate_id=data.candidate_id)


# E9 - GET - get the positions alredy voted by a voter

@app.get("/Votes/{voter_roll}")
def get_positions_voted(voter_roll,token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "student":
        raise HTTPException(status_code=403, detail="Only students can view voting history")
    if voter_roll != payload["username"]:
        raise HTTPException(status_code=403, detail="You can only view your own voting history")
    return functions.get_student_votes (roll_no=voter_roll)
                            

# E10 - GET - get the results of the election

@app.get("/Results")
def get_results(token: str = Header(None)):
    payload = functions.verify_token(token=token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload["role"] != "election_commission":
        raise HTTPException(status_code=403, detail="Only Election Commission can view results")
    phase = functions.get_current_phase()
    if phase != "results":
        raise HTTPException(status_code=400, detail="Results are not currently available")  
    return functions.get_results()