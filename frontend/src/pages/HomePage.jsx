import { ArrowRight, ArrowUpRight, BookOpenCheck, BriefcaseBusiness, Check, Code2, GraduationCap, Laptop, Play, Sparkles, TerminalSquare } from 'lucide-react'
import { Link } from 'react-router-dom'
import ButtonLink from '../components/ButtonLink'
import CourseCard from '../components/CourseCard'
import SectionHeading from '../components/SectionHeading'
import { courses, featuredCourseSlugs } from '../data/courses'

const pathways = [
  { icon: Code2, title: 'Learn by doing', text: 'Short, clear lessons lead into hands-on practice so concepts stick.' },
  { icon: BriefcaseBusiness, title: 'Practice with purpose', text: 'Build projects and develop a portfolio that reflects your skills.' },
  { icon: GraduationCap, title: 'Grow from anywhere', text: 'Learn online at your own pace, without relocating for training.' },
]

export default function HomePage() {
  const featured = featuredCourseSlugs.map((slug) => courses.find((course) => course.slug === slug))
  return (
    <>
      <section className="hero-section">
        <div className="hero-grid-pattern" aria-hidden="true" />
        <div className="container hero-content">
          <div className="hero-copy">
            <span className="hero-kicker"><Sparkles size={15} /> Your next chapter starts here</span>
            <h1>Learn. Build.<br /><span>Get Career Ready.</span></h1>
            <p className="hero-description">Free online software learning, practical projects, and guided internship programs—built to help you move forward from wherever you are.</p>
            <div className="hero-actions"><ButtonLink to="/courses">Explore courses <ArrowRight size={17} /></ButtonLink><ButtonLink to="/internships" variant="outline-light">Apply for internship <ArrowUpRight size={16} /></ButtonLink></div>
            <div className="hero-note"><Check size={15} /> Learn at your own pace <span /> <Check size={15} /> Practice with real-world projects</div>
          </div>
          <div className="hero-visual" aria-label="Illustration of a coding lesson on a laptop">
            <div className="visual-glow" />
            <div className="floating-tag tag-top"><span className="tag-dot" /> Learning in progress</div>
            <div className="code-window">
              <div className="window-toolbar"><div className="window-dots"><i /><i /><i /></div><span>hello_world.py</span><TerminalSquare size={16} /></div>
              <div className="editor-body"><div className="editor-lines"><span>01</span><span>02</span><span>03</span><span>04</span><span>05</span><span>06</span></div><div className="code-sample"><span className="code-purple">def</span> <span className="code-yellow">build_future</span>():<br />&nbsp;&nbsp;skills = [<span className="code-green">"learn"</span>,<br />&nbsp;&nbsp;&nbsp;&nbsp;<span className="code-green">"practice"</span>, <span className="code-green">"create"</span>]<br />&nbsp;&nbsp;<span className="code-purple">return</span> <span className="code-yellow">next_step</span>(skills)<br /><br /><span className="code-blue">print</span>(<span className="code-yellow">build_future</span>())</div></div>
              <div className="terminal-output"><span>▶</span> Building something great... <b>●</b></div>
              <div className="visual-bottom"><div className="visual-avatar"><GraduationCap size={19} /></div><div><strong>One lesson at a time</strong><small>Every expert started somewhere</small></div><div className="visual-progress"><span /></div></div>
            </div>
            <div className="floating-tag tag-bottom"><div className="play-badge"><Play size={12} fill="currentColor" /></div><div><strong>Keep learning</strong><small>Your pace. Your path.</small></div></div>
            <div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" />
          </div>
        </div>
        <div className="hero-bottom container"><span>Learn a skill. Put it to work.</span><span className="hero-scroll"><i /> Explore the platform</span></div>
      </section>

      <section className="pathway-strip">
        <div className="container pathway-grid">{pathways.map(({ icon: Icon, title, text }) => <article className="pathway-item" key={title}><div className="pathway-icon"><Icon size={20} /></div><div><h3>{title}</h3><p>{text}</p></div></article>)}</div>
      </section>

      <section className="section container">
        <SectionHeading eyebrow="Choose your starting point" title="Skills for the work ahead" description="Explore thoughtfully structured courses, designed to turn curiosity into practical capability." action={<Link className="text-link" to="/courses">Browse all courses <ArrowRight size={16} /></Link>} />
        <div className="course-grid">{featured.map((course) => <CourseCard key={course.slug} course={course} />)}</div>
      </section>

      <section className="learning-feature">
        <div className="container feature-grid">
          <div className="feature-illustration">
            <div className="feature-browser"><div className="feature-browser-head"><span /><span /><span /></div><div className="feature-browser-content"><div className="feature-sidebar"><i /><i /><i /><i /></div><div className="feature-lesson"><span className="mini-label">PYTHON · CHAPTER 01</span><h3>Start with the basics</h3><p>Every big idea begins with one small step.</p><div className="fake-code"><span className="code-purple">message</span> = <span className="code-green">"Hello, future!"</span><br /><span className="code-blue">print</span>(message)</div><div className="fake-progress"><span /></div></div></div></div>
            <div className="feature-float"><BookOpenCheck size={18} /><span><b>Learn in small steps</b><small>Save your progress as you go</small></span></div>
          </div>
          <div className="feature-copy"><span className="eyebrow">A better way to learn</span><h2>Understand the why.<br /><span>Build the how.</span></h2><p>Move from fundamentals to guided examples, chapter assessments, and mini projects—all in one calm, focused learning space.</p><ul><li><Check size={16} /> Clear explanations and runnable examples</li><li><Check size={16} /> Bite-sized lessons with progress tracking</li><li><Check size={16} /> Chapter assessments to check your understanding</li></ul><ButtonLink to="/learn/python-programming">Preview a lesson <ArrowRight size={16} /></ButtonLink></div>
        </div>
      </section>

      <section className="internship-promo">
        <div className="container promo-inner"><div className="promo-icon"><Laptop size={26} /></div><div><span className="eyebrow">Learn. Apply. Grow.</span><h2>Turn practice into experience.</h2><p>Explore structured online internships with guided assignments, project reviews, and a clear completion path.</p></div><ButtonLink to="/internships" variant="white">Explore internships <ArrowRight size={16} /></ButtonLink></div>
      </section>

      <section className="section container bottom-cta"><div><span className="eyebrow">Built for curious minds</span><h2>Your next skill can start today.</h2><p>Pick a topic, follow a path, and make something you’re proud of.</p></div><div className="bottom-cta-actions"><ButtonLink to="/register">Create your free account <ArrowRight size={16} /></ButtonLink><Link to="/about" className="text-link">Get to know JoduSkills</Link></div></section>
    </>
  )
}
