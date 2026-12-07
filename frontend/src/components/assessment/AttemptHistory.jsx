export default function AttemptHistory({ attempts }) {
  return (
    <section className="attempt-history" aria-labelledby="attempt-history-title">
      <h3 id="attempt-history-title">Attempt history</h3>
      {attempts.length ? <ol>
        {attempts.map((attempt) => (
          <li key={attempt.attemptNumber}>
            <span>Attempt {attempt.attemptNumber}</span>
            <strong className={attempt.isPassed ? 'attempt-passed' : 'attempt-failed'}>{attempt.percentage}% · {attempt.isPassed ? 'Passed' : 'Retry required'}</strong>
          </li>
        ))}
      </ol> : <p>No attempts recorded in this demo session.</p>}
    </section>
  )
}
