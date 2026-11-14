import { useState, useEffect } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8001";

function App() {

  const [phase, setPhase] = useState("");
  const [page, setPage] = useState("vote");
  const [candidates, setCandidates] = useState([]);
  const [results, setResults] = useState([]);
  const [message, setMessage] = useState("");

  // Get election details
  useEffect(() => {

    fetch(API_URL + "/Election/phase")
      .then(response => response.json())
      .then(data => setPhase(data))
      .catch(() => setMessage("Cannot connect to backend"));

    fetch(API_URL + "/Candidates")
      .then(response => response.json())
      .then(data => setCandidates(data))
      .catch(() => setMessage("Cannot load candidates"));

  }, []);

  // Get election results
  function showResults() {

    fetch(API_URL + "/Results")
      .then(response => response.json())
      .then(data => setResults(data))
      .catch(() => setMessage("Cannot load results"));

  }

  return (
    <div className="app">

      <header className="header">
        <h1>CAMPUS BALLOT</h1>
        <h2>Class Representative Election 2026</h2>
        <h3>Current Phase: {phase || "Loading..."}</h3>
      </header>

      <nav className="navbar">

        <button onClick={() => setPage("vote")}>
          Vote
        </button>

        <button onClick={() => setPage("nominate")}>
          Nominate
        </button>

        <button onClick={() => setPage("office")}>
          Election Office
        </button>

      </nav>

      <div className="container">

        {message && <p className="message">{message}</p>}

        {/* Vote section */}

        {page === "vote" && (

          <section className="section">

            <h2>Approved Candidates</h2>

            {phase === "voting" ? (

              candidates
                .filter(candidate => candidate.status === "approved")
                .map(candidate => (

                  <div className="card" key={candidate.id}>
                    <h3>{candidate.name}</h3>
                    <p>Roll Number: {candidate.roll_no}</p>
                    <p>Position: {candidate.position}</p>
                    <p>Manifesto: {candidate.manifesto}</p>
                  </div>

                ))

            ) : (
              <p>Voting is not currently open.</p>
            )}

          </section>

        )}

        {/* Nomination section */}

        {page === "nominate" && (

          <section className="section">

            <h2>Candidate Nominations</h2>

            {phase === "nomination" ? (

              candidates.map(candidate => (

                <div className="card" key={candidate.id}>
                  <h3>{candidate.name}</h3>
                  <p>Roll Number: {candidate.roll_no}</p>
                  <p>Position: {candidate.position}</p>
                  <p>Status: {candidate.status}</p>
                </div>

              ))

            ) : (
              <p>Nominations are not currently open.</p>
            )}

          </section>

        )}

        {/* Election office section */}

        {page === "office" && (

          <section className="section">

            <h2>Election Office</h2>

            {phase === "nomination" && (
              <p>Candidate approval is available during nomination.</p>
            )}

            {phase === "voting" && (
              <p>Election voting is currently in progress.</p>
            )}

            {phase === "result" && (
              <p>The election is in the result phase.</p>
            )}

            {phase === "closed" && (

              <>
                <h3>Election Results</h3>

                <button onClick={showResults}>
                  Show Results
                </button>

                {results.map((result, index) => (

                  <div className="card" key={index}>
                    <h3>{result.candidate_name}</h3>
                    <p>Position: {result.position}</p>
                    <p>Total Votes: {result.votes}</p>
                  </div>

                ))}

              </>

            )}

          </section>

        )}

      </div>

    </div>
  );
}

export default App;