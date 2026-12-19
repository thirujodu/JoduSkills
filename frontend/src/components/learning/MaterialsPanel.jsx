import { Download, ExternalLink, FileText } from 'lucide-react'

export default function MaterialsPanel({ materials, downloadingId, onDownload }) {
  if (!materials.length) return <div className="learning-empty-panel"><FileText size={24} /><h2>No study materials yet</h2><p>Published downloads and links for this lesson will appear here.</p></div>
  return (
    <div className="learning-resource-panel">
      <div className="resource-panel-heading"><div><span className="eyebrow">KEEP LEARNING</span><h2>Study materials</h2><p>Use these published resources for revision and offline study.</p></div><span>{materials.length} resources</span></div>
      <div className="materials-grid">{materials.map((item) => (
        <article className="material-card" key={item.id}><span className="material-icon"><FileText size={22} /></span><span className="eyebrow">{item.resource_type?.replaceAll('_', ' ')}</span><h3>{item.title}</h3><p>{item.description}</p>{item.external_url ? <a className="button button-outline" href={item.external_url} target="_blank" rel="noreferrer">Open resource <ExternalLink size={15} /></a> : item.download_url ? <button type="button" className="button button-primary" onClick={() => onDownload(item)} disabled={downloadingId === item.id}><Download size={16} />{downloadingId === item.id ? 'Downloading…' : 'Download'}</button> : null}</article>
      ))}</div>
    </div>
  )
}
