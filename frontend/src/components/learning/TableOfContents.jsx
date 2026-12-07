import { useState } from 'react'
import { ArrowRight, BookOpen, Download, X } from 'lucide-react'
import { downloadTextFile } from '../../utils/format'

export default function TableOfContents({ sections, topic, topics, activeIndex, open, onClose, onSelectTopic }) {
  const [activeSection, setActiveSection] = useState('')

  function downloadNotes() {
    const notes = [
      topic.title,
      '',
      topic.introduction,
      '',
      topic.explanation,
      '',
      `Example:\n${topic.code}\n\nOutput:\n${topic.output}`,
      '',
      `Summary:\n${topic.summary}`,
    ].join('\n')
    downloadTextFile(`${topic.slug}-study-notes.txt`, notes)
  }

  return (
    <aside className={`learning-toc ${open ? 'learning-toc-open' : ''}`} aria-label="Lesson resources">
      <div className="toc-heading">
        <span className="eyebrow">LESSON RESOURCES</span>
        <button type="button" className="icon-button toc-close" aria-label="Close lesson resources" onClick={onClose}><X size={18} /></button>
      </div>
      <nav className="toc-card" aria-label="On this page">
        <span className="eyebrow">ON THIS PAGE</span>
        {sections.map((section) => (
          <a
            className={activeSection === section.id ? 'toc-link active' : 'toc-link'}
            href={`#${section.id}`}
            key={section.id}
            onClick={() => { setActiveSection(section.id); onClose() }}
          >
            {section.title}
          </a>
        ))}
      </nav>
      <div className="toc-download">
        <div className="download-icon"><Download size={17} /></div>
        <strong>Study offline</strong>
        <p>Save a copy of this lesson’s notes and code example.</p>
        <button type="button" onClick={downloadNotes}><Download size={14} /> Download notes</button>
      </div>
      <div className="related-topics">
        <span className="eyebrow">RELATED TOPICS</span>
        {[-1, 1].map((offset) => {
          const relatedTopic = topics[activeIndex + offset]
          if (!relatedTopic) return null
          return (
            <button type="button" key={relatedTopic.slug} onClick={() => { onSelectTopic(relatedTopic.slug); onClose() }}>
              <span>{relatedTopic.title}</span><ArrowRight size={13} />
            </button>
          )
        })}
        {!topics.length && <span><BookOpen size={13} /> Course topics</span>}
      </div>
    </aside>
  )
}
