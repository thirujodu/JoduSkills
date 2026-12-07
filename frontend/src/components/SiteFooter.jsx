import { ArrowUpRight, Mail, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'

const currentYear = new Date().getFullYear()

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <div className="footer-brand">
          <Link to="/" className="brand-lockup"><img src="/brand-assets/logo.webp.png" alt="" className="brand-symbol" /><img src="/brand-assets/brand-name.webp.png" alt="JoduSkills" className="brand-wordmark" /></Link>
          <p>Learn software skills from wherever you are. Build practical experience, one project at a time.</p>
          <div className="footer-contact"><span><Mail size={15} /> hello@joduskills.com</span><span><MapPin size={15} /> Online, India</span></div>
        </div>
        <div className="footer-column"><h3>Explore</h3><Link to="/courses">All courses</Link><Link to="/projects">Mini projects</Link></div>
        <div className="footer-column"><h3>Get career ready</h3><Link to="/internships">Internships</Link><Link to="/certificates">Certificates</Link><Link to="/certificate-verification">Verify a certificate</Link><Link to="/dashboard">Student dashboard</Link></div>
        <div className="footer-column"><h3>JoduSkills</h3><Link to="/about">About us</Link><Link to="/contact">Contact us</Link><Link to="/faq">FAQs</Link></div>
      </div>
      <div className="footer-bottom"><span>© {currentYear} JoduSkills. Founded by Jodu Thirupathaiah.</span><div><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/refund-policy">Refund policy</Link></div><a href="#top" className="back-top">Back to top <ArrowUpRight size={14} /></a></div>
    </footer>
  )
}
