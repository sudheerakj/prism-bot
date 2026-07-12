export default function SoonPanel({ icon, title, description }) {
  return (
    <div className="soon-panel">
      <div className="icon">{icon}</div>
      <h3>{title}</h3>
      <p style={{ maxWidth: 440, margin: '0 auto' }}>{description}</p>
    </div>
  )
}
