import { BookOpen, BrainCircuit, ClipboardCheck, Code2, FileText, GraduationCap } from 'lucide-react'

const tabs = [
  { id: 'lesson', label: 'Tutorial', Icon: BookOpen },
  { id: 'examples', label: 'Code Examples', Icon: Code2 },
  { id: 'interview', label: 'Interview Q&A', Icon: BrainCircuit },
  { id: 'exercises', label: 'Practice', Icon: ClipboardCheck },
  { id: 'materials', label: 'Study Materials', Icon: FileText },
  { id: 'quiz', label: 'Assessment', Icon: GraduationCap },
]

export default function LearningTabs({ activeTab, onChange, availableTabIds }) {
  const visibleTabs = availableTabIds
    ? tabs.filter((tab) => availableTabIds.includes(tab.id))
    : tabs

  function handleKeyDown(event, index) {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
    event.preventDefault()
    const nextIndex = event.key === 'Home' ? 0 : event.key === 'End' ? visibleTabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + visibleTabs.length) % visibleTabs.length
    onChange(visibleTabs[nextIndex].id)
    event.currentTarget.parentElement?.querySelectorAll('[role="tab"]')[nextIndex]?.focus()
  }

  return (
    <div className="learning-tabs" role="tablist" aria-label="Lesson resources">
      {visibleTabs.map((tab, index) => (
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === tab.id}
          aria-controls={`panel-${tab.id}`}
          tabIndex={activeTab === tab.id ? 0 : -1}
          className={activeTab === tab.id ? 'learning-tab selected' : 'learning-tab'}
          key={tab.id}
          onClick={() => onChange(tab.id)}
          onKeyDown={(event) => handleKeyDown(event, index)}
        >
          <tab.Icon size={16} />
          <span>{tab.label}</span>
        </button>
      ))}
    </div>
  )
}
