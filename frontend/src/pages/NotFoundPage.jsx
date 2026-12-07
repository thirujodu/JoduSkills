import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight } from 'lucide-react'

export default function NotFoundPage() {
  return <section className="not-found container"><span className="not-found-code">404</span><span className="eyebrow">THIS PAGE TOOK A DIFFERENT PATH</span><h1>We can’t find that page.</h1><p>The link may be old or the page may have moved. Let’s help you find your next step.</p><div><Link className="button button-primary" to="/"><ArrowLeft size={16} /> Back home</Link><Link className="text-link" to="/courses">Explore courses <ArrowRight size={15} /></Link></div></section>
}
