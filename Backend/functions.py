from sqlalchemy import Integer, String, Column, create_engine, DateTime, ForeignKey
from sqlalchemy.orm import Session, declarative_base
from datetime import  datetime,timedelta,timezone
import jwt     # pyright:ignore
from argon2 import PasswordHasher     # pyright:ignore
from argon2.exceptions import VerifyMismatchError     # pyright:ignore

DB_path = "Elections.db"
engine = create_engine(f"sqlite:///{DB_path}")
Base = declarative_base()

class Candidates(Base):
    __tablename__ = "Candidates"
    id = Column(Integer, primary_key=True)
    roll_no = Column(String)
    name = Column(String)
    position = Column(String)
    manifesto = Column(String)
    status = Column(String)
    nominated_on = Column(DateTime, default=datetime.now)

class Votes(Base):
    __tablename__ = "Votes"
    id = Column(Integer, primary_key=True)
    position = Column(String)
    candidate_id = Column(Integer, ForeignKey("Candidates.id"))
    voter_roll = Column(String)
    voted_on = Column(DateTime, default=datetime.now)

class Election(Base):
    __tablename__ = "Election"
    id = Column(Integer, primary_key=True)
    phase = Column(String)

class User(Base):
    __tablename__ = "User"
    User_id = Column(Integer, primary_key=True)
    Username = Column(String, unique=True)
    Password = Column(String)
    roll_no = Column(String)
    role = Column(String, default="student")

Base.metadata.create_all(engine)

ph = PasswordHasher()
ACCESS_TOKEN_EXPIRY = 15
REFRESH_TOKEN_EXPIRY = 7 * 24 * 60
SECRET_CODE = "UF47T437"
ALGORITHM = "HS256"


# getting all candidates with their positions and approved people only
def get_all_candidates(position:str=None, approved_only:bool=False):
    session = Session(engine)
    candidates = session.query(Candidates)
    if position is not None:
        candidates = candidates.filter(Candidates.position == position)
    if approved_only is True:
        candidates = candidates.filter(Candidates.status == "approved")
    response = []
    for candidate in candidates:
        candidate_list = {
            "id":candidate.id,
            "roll_no": candidate.roll_no,
            "name": candidate.name,
            "position": candidate.position,
            "manifesto": candidate.manifesto,
            "status": candidate.status,
            "nominated_on": candidate.nominated_on
        }
        response.append(candidate_list)
    session.close()
    return response

# getting candidate by candidate id

def get_candidate_by_id(candidate_id:int):
    session = Session(engine)
    candidate = session.query(Candidates).filter(Candidates.id == candidate_id).first()
    if candidate is not None:
        response = {
            "id": candidate.id,
            "roll_no": candidate.roll_no,
            "name": candidate.name,
            "position": candidate.position,
            "manifesto": candidate.manifesto,
            "status": candidate.status,
            "nominated_on": candidate.nominated_on
        }
    else:
        response = None
    session.close()
    return response

# nominating a candidate
def nominate_candidate(roll_no:str, name:str, position:str, manifesto:str):
    session = Session(engine)
    candidate = Candidates(roll_no=roll_no, name=name, position=position, manifesto=manifesto, status="nominated")
    session.add(candidate)
    session.commit()
    response = { 
            "id": candidate.id,    
            "roll_no": candidate.roll_no,
            "name": candidate.name,
            "position": candidate.position,
            "manifesto": candidate.manifesto,
            "status": candidate.status,
            "nominated_on": candidate.nominated_on
        }
    
    session.close()
    return response

# Approve a nomination. 
def approve_candidate(candidate_id: int):
    session = Session(engine)
    candidate = session.query(Candidates).filter(Candidates.id == candidate_id).first()
    if candidate is None:
        session.close()
        return None
    if candidate.status != "nominated":
        session.close()
        return None
    candidate.status = "approved"
    session.commit()
    response = {
        "id": candidate.id,
        "roll_no": candidate.roll_no,
        "name": candidate.name,
        "status": candidate.status,
        "position": candidate.position
    }
    session.close()
    return response

# withdraw a nomination.
def withdraw_candidate(roll_no: str):
    session = Session(engine)
    candidate = session.query(Candidates).filter(Candidates.roll_no == roll_no).first()
    response = None
    if candidate is not None:
        if candidate.status == "nominated" or candidate.status == "approved":
            candidate.status = "withdrawn"
            session.commit()
            response = {
                "id": candidate.id,
                "roll_no": candidate.roll_no,
                "name": candidate.name,
                "status": candidate.status,
                "position": candidate.position
            }
    session.close()
    return response


# show the current election phase
def get_current_phase():
    session =Session(engine)
    current_phase = session.query(Election).order_by(Election.id).first()
    if current_phase is not None:
        phase = current_phase.phase
    else:
        phase = None
    session.close()
    return phase

# move to the election next phase
def move_to_next_phase():
    session = Session(engine)
    current_phase = session.query(Election).order_by(Election.id).first()
    if current_phase is None:
        current_phase = Election(phase="nomination")
        session.add(current_phase)
    elif current_phase.phase == "nomination":
        current_phase.phase = "voting"
    elif current_phase.phase == "voting":
        current_phase.phase = "closed"
    elif current_phase.phase == "closed":
        session.query(Votes).delete()
        session.query(Candidates).delete()
        current_phase.phase = "nomination"
    else:
        session.close()
        return None
    session.commit()
    phase = current_phase.phase
    session.close()
    return phase


#  Cast a vote: voter's roll number and candidate. The position comes from the candidate. 
def cast_vote(voter_roll:str, candidate_id:int):
    session =Session(engine)
    candidate = session.query(Candidates).filter(Candidates.id == candidate_id).first()
    if candidate is None:
        session.close()
        return None
    if candidate.status != "approved":
        session.close()
        return None
    student_votes = session.query(Votes).filter(Votes.voter_roll == voter_roll).all()
    for vote in student_votes:
        if vote.position == candidate.position:
            session.close()
            return None
        else:
            continue
    new_vote = Votes(position=candidate.position, candidate_id=candidate.id, voter_roll=voter_roll)
    session.add(new_vote)
    session.commit()
    response = {
        "vote_id": new_vote.id,
        "position": new_vote.position,
        "candidate_id": new_vote.candidate_id,
        "voter_roll": new_vote.voter_roll,
        "voted_on": new_vote.voted_on
    }
    session.close()
    return response

# Get the positions a student has already voted in, by roll number (not who they voted for). 

def get_student_votes(roll_no):
    session = Session(engine)
    votes = session.query(Votes).filter(Votes.voter_roll == roll_no).all()
    voted = []
    for vote in votes:
        if vote.position not in voted:
            voted.append(vote.position)
    session.close()
    return voted


# Get the results: for each position, the votes for each candidate and the winner. 
def get_results():
    session = Session(engine)
    candidates = session.query(Candidates).filter(Candidates.status == "approved").all()
    results = [] 
    for candidate in candidates:
        total_votes = session.query(Votes).filter(Votes.candidate_id == candidate.id).count()
        candidate_data = {
            "position": candidate.position,
            "candidate_id": candidate.id,
            "candidate_name": candidate.name,
            "votes": total_votes
        }
        results.append(candidate_data)
    session.close()
    return results


# -------------Token--------------

def create_token(username: str, token_type: str, role: str):
    if token_type == "refresh":
        expiry_minutes = REFRESH_TOKEN_EXPIRY
    else:
        expiry_minutes = ACCESS_TOKEN_EXPIRY
    payload = {
        "username": username,
        "role": role,
        "token_type": token_type,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)
    }
    return jwt.encode(payload=payload, key=SECRET_CODE, algorithm=ALGORITHM)




def verify_token(token: str, token_type: str = "access"):
    if not token:
        return False
    try:
        payload = jwt.decode(jwt=token, key=SECRET_CODE, algorithms=[ALGORITHM])
        if payload.get("token_type") == token_type:
            return payload.get("username")
        return False
    except jwt.PyJWTError:
        return False

def register_user(username, password, roll_no):
    session = Session(engine)
    user_exists = session.query(User).filter(User.Username == username).first()
    if user_exists is not None:
        session.close()
        return False
    hashed_password = ph.hash(password)
    new_user = User(Username=username,Password=hashed_password,roll_no=roll_no,role="student")
    session.add(new_user)
    session.commit()
    session.close()
    return True



def verify_login(username: str, password: str):
    session = Session(engine)
    user = session.query(User).filter(User.Username == username).first()
    if user is None:
        session.close()
        return None
    try:
        ph.verify(user.Password, password)
        access_token = create_token(username, "access",user.role)
        refresh_token = create_token(username, "refresh",user.role)
        session.close()
        return {"access_token": access_token, "refresh_token": refresh_token}
    except VerifyMismatchError:
        session.close()
        return None

def get_user_role(username):
    session = Session(engine)
    user = session.query(User).filter(User.Username == username).first()
    if user is None:
        session.close()
        return None
    role = user.role
    session.close()
    return role