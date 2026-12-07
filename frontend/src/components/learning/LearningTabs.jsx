const tabs = [
  { id: 'examples', label: 'Examples' },
  { id: 'interview', label: 'Interview' },
  { id: 'exercises', label: 'Practice' },
  { id: 'materials', label: 'Materials' },
  { id: 'quiz', label: 'Assessment' },
]

export default function LearningTabs({ activeTab, onChange }) {
  return (
    <div className="learning-tabs" role="group" aria-label="Optional lesson resources">
      {tabs.map((tab) => (
        <button
          type="button"
          aria-pressed={activeTab === tab.id}
          className={activeTab === tab.id ? 'learning-tab selected' : 'learning-tab'}
          key={tab.id}
          onClick={() => onChange(activeTab === tab.id ? 'lesson' : tab.id)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}
