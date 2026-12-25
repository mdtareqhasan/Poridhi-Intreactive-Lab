import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import '../styles/guide.css';
import '../styles/workspace.css';
import './progress.css';

interface Leader {
  rank: number;
  id: string;
  email: string;
  role: string;
  me: boolean;
  labsCompleted: number;
  labsStarted: number;
  stepsPassed: number;
  conceptScore: number;
  totalAttempts: number;
}

/** Leaderboard: ranked by completed labs, then passed steps and concept score. */
export function LeaderboardPage() {
  const [leaders, setLeaders] = useState<Leader[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ leaders: Leader[] }>('/leaderboard')
      .then((r) => setLeaders(r.leaders))
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">{error}</div>
      </div>
    );
  }
  if (!leaders) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">Loading leaderboard…</div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="crumbs">
        <Link to="/app/lab-groups">Lab groups</Link>
        <span className="sep">/</span>
        <span>Leaderboard</span>
      </div>
      <h1 className="page-title">Leaderboard</h1>
      <p className="page-sub">Ranked by completed labs, then verified steps — checks cannot be faked.</p>

      <div className="details-panel" style={{ marginTop: 18 }}>
        {leaders.length === 0 ? (
          <p style={{ color: 'var(--c-ink-3)' }}>No students yet — be the first to finish a lab.</p>
        ) : (
          <table className="guide-table leaderboard-table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Student</th>
                <th>Labs done</th>
                <th>Steps passed</th>
                <th>Concept</th>
                <th>Attempts</th>
              </tr>
            </thead>
            <tbody>
              {leaders.map((l) => (
                <tr key={l.id} className={l.me ? 'lb-me' : undefined}>
                  <td>
                    <span className={`lb-rank lb-rank-${l.rank <= 3 ? l.rank : 0}`}>{l.rank}</span>
                  </td>
                  <td>
                    {l.email} {l.me && <span className="chip chip-success">You</span>}
                  </td>
                  <td className="mono">{l.labsCompleted}</td>
                  <td className="mono">{l.stepsPassed}</td>
                  <td className="mono">{l.conceptScore}</td>
                  <td className="mono">{l.totalAttempts}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
