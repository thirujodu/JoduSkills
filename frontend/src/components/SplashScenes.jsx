const titleLetters = Array.from('JoduSkills')
const particleOffsets = [
  [-72, -38], [-38, -88], [58, -66],
  [86, 18], [36, 82], [-70, 54],
]

export default function SplashBrandScene() {
  return (
    <div className="splash-brand" aria-hidden="true">
      <span className="splash-brand__logo-frame">
        <span className="splash-brand__logo-ring splash-brand__logo-ring--outer" />
        <span className="splash-brand__logo-ring splash-brand__logo-ring--inner" />
        <span className="splash-brand__particle-field">
          {particleOffsets.map(([x, y], index) => (
            <span
              className="splash-brand__particle"
              key={index}
              style={{
                '--particle-x': `${x}px`,
                '--particle-y': `${y}px`,
                '--particle-delay': `${index * 55}ms`,
              }}
            />
          ))}
        </span>
        <span className="splash-brand__logo-surface">
          <img className="splash-brand__logo" src="/brand-assets/logo.webp.png" alt="" />
          <span className="splash-brand__logo-sweep" />
        </span>
      </span>
      <h1 className="splash-brand__title" aria-label="JoduSkills">
        {titleLetters.map((letter, index) => (
          <span
            className="splash-brand__title-letter"
            key={`${letter}-${index}`}
            style={{ '--letter-delay': `${index * 165}ms` }}
          >
            {letter}
          </span>
        ))}
        <span className="splash-brand__title-sweep" />
      </h1>
      <p className="splash-brand__tagline">Online Internship for Future Innovators</p>
    </div>
  )
}
