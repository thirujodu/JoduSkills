import { Link } from 'react-router-dom'
import { ArrowRight, BadgeCheck, Code2, Mail, ShieldCheck } from 'lucide-react'
import { courses } from '../data/courses'
import CourseCard from '../components/CourseCard'

const projects = [
  { title: 'Personal welcome message', level: 'Starter', topic: 'Python', text: 'Ask for a name, then print a friendly personalized greeting.' },
  { title: 'Study session planner', level: 'Starter', topic: 'Web development', text: 'Create a responsive page that helps learners organize a simple weekly plan.' },
  { title: 'Reading list tracker', level: 'Practice', topic: 'JavaScript', text: 'Add, complete, and remove items from a small interactive reading list.' },
]

const faqs = [
  ['Who can learn on JoduSkills?', 'Students, graduates, and anyone curious about building software skills can explore the learning materials.'],
  ['Do I need to relocate to take a course?', 'No. The platform is designed for online, self-paced learning from wherever you are.'],
  ['Are course materials free?', 'Course discovery and the learning demonstrations on this frontend are free. Program terms should be reviewed before joining a paid internship.'],
  ['When is an internship certificate issued?', 'Only after the learner completes the program requirements and successfully passes project evaluation. Payment alone does not qualify.'],
  ['Can I pay online right now?', 'No. Checkout is a clearly marked demonstration only. Real payment processing is not enabled.'],
]

export default function ContentPage({ type }) {
  if (type === 'projects') return <div className="container page-wrap"><section className="page-intro"><span className="eyebrow">Learn by making</span><h1>Mini projects, real practice.</h1><p>Small, achievable project prompts help turn new concepts into something you can show.</p></section><div className="project-grid">{projects.map((project) => <article className="project-card" key={project.title}><div className="project-card-icon"><Code2 size={20} /></div><div className="project-topic">{project.topic}<span>{project.level}</span></div><h2>{project.title}</h2><p>{project.text}</p><Link to={`/learn/${project.topic.toLowerCase().replaceAll(' ', '-')}`} className="text-link">View learning path <ArrowRight size={15} /></Link></article>)}</div></div>

  if (type === 'certificates') return <div className="container page-wrap"><section className="page-intro"><span className="eyebrow">JoduSkills certificates</span><h1>Official certificates are coming soon.</h1><p>JoduSkills has not enabled official certificate issuance.</p></section><div className="certificate-info"><div className="certificate-preview"><div className="certificate-topline"><span>JODUSKILLS</span><BadgeCheck size={24} /></div><div className="certificate-content"><span>PREVIEW ONLY</span><h2>Certificate of Completion</h2><p>This visual example is not an issued certificate and does not confirm program completion.</p><div className="certificate-lines"><span>LEARNER NAME</span><span>PROGRAM / PROJECT</span></div><small>Demonstration preview — not an issued certificate</small></div></div><div className="certificate-copy"><ShieldCheck size={24} /><h2>Coming Soon</h2><p>Official certificates will remain unavailable until JoduSkills verifies the complete program and evaluation requirements.</p></div></div></div>

  if (type === 'verification') return <div className="container page-wrap narrow-page"><section className="page-intro"><span className="eyebrow">Certificate verification</span><h1>Verification is coming soon.</h1><p>Official certificate issuance and verification are not available yet.</p></section><article className="policy-card"><ShieldCheck size={23} /><div><h2>Coming Soon</h2><p>JoduSkills has not issued official certificates. No certificate status can currently be confirmed.</p></div></article></div>

  if (type === 'about') return <div className="container page-wrap about-page"><section className="page-intro"><span className="eyebrow">About JoduSkills</span><h1>Opportunity should travel further.</h1><p>JoduSkills is being built to help students and graduates learn software technologies online, practice useful skills, and grow without needing to move to a city for training.</p></section><section className="about-story"><div className="about-mark"><img src="/brand-assets/logo.webp.png" alt="JoduSkills logo" /></div><div><span className="eyebrow">OUR APPROACH</span><h2>Clear lessons. Practical work. A path you can follow.</h2><p>Our learning experience pairs concise explanations with examples, exercises, and projects. Online internships are designed to add structured practice and feedback to that foundation.</p><p>JoduSkills was founded by <strong>Jodu Thirupathaiah</strong>. The platform is growing step by step, with an emphasis on useful learning and transparent expectations.</p><Link className="text-link" to="/courses">Explore learning paths <ArrowRight size={15} /></Link></div></section><div className="about-values">{[['Access', 'Learn from home, at a pace that works for you.'], ['Practice', 'Build understanding by trying ideas yourself.'], ['Transparency', 'Clear expectations, without inflated promises.']].map(([title, text]) => <article key={title}><span className="eyebrow">{title}</span><p>{text}</p></article>)}</div></div>

  if (type === 'contact') return <div className="container page-wrap contact-page"><section className="page-intro"><span className="eyebrow">We’re here to help</span><h1>Get in touch.</h1><p>Questions about learning paths or internship programs? Email our support contact.</p></section><div className="contact-grid"><div className="contact-aside"><div className="contact-icon"><Mail size={21} /></div><h2>JoduSkills support</h2><p>For support and privacy questions, email us directly. Please do not include passwords, payment details, or other sensitive information.</p><a href="mailto:hello@joduskills.com">hello@joduskills.com <ArrowRight size={14} /></a></div><div className="contact-form"><h2>Contact by email</h2><p>Your email application will open so you can send your message directly. The website does not collect or store a contact form submission.</p><a className="button button-primary" href="mailto:hello@joduskills.com">Email support <ArrowRight size={15} /></a></div></div></div>

  if (type === 'faq') return <div className="container page-wrap narrow-page"><section className="page-intro"><span className="eyebrow">Frequently asked questions</span><h1>Good to know.</h1><p>Quick answers about learning, internships, and the current demo platform.</p></section><div className="question-library">{faqs.map(([question, answer]) => <details className="library-question" key={question}><summary>{question}<span className="summary-plus">+</span></summary><p>{answer}</p></details>)}</div><p className="faq-contact">Still have questions? <Link to="/contact">Contact our team <ArrowRight size={14} /></Link></p></div>

  const policies = {
    privacy: {
      title: 'Privacy notice',
      summary: 'JoduSkills processes information needed to provide learning accounts, course progress, assessments, and platform security.',
      sections: [
        ['Information used', 'Registration provides a username, name, email address, and password. Optional profile information may include phone number, qualification, graduation year, college, biography, location, and profile image. The learning service also records course enrollment, progress, bookmarks, and assessment responses.'],
        ['How it is used', 'Information is used to operate accounts, provide learning features, calculate assessment results, maintain progress, and protect the platform. Passwords are handled by Django authentication and are not stored in browser local storage. Refresh credentials use an HttpOnly cookie; access credentials remain in memory.'],
        ['Payments and retention', 'Live payments and official certificate issuance are disabled. JoduSkills has not yet published its hosting-provider details, data location, retention schedule, or account-deletion process. These details must be confirmed before public registration opens.'],
        ['Privacy requests', 'For questions or requests to access, correct, or delete account information, contact hello@joduskills.com. JoduSkills may need to verify your identity before responding.'],
      ],
    },
    terms: {
      title: 'Terms of use',
      summary: 'These interim terms describe the current JoduSkills learning service. They are not a substitute for review by a qualified legal professional.',
      sections: [
        ['Using an account', 'Provide accurate account information, keep your sign-in details private, and do not use the platform to interfere with other learners, bypass access controls, or submit another person’s private information.'],
        ['Learning content', 'Courses and learning materials are for educational practice. Course access or completion does not promise a job, qualification, or particular learning outcome. Respect the rights and privacy of JoduSkills and other learners.'],
        ['Unavailable services', 'Live payment processing, paid internship enrollment, and official certificate issuance are currently disabled. Published program details are informational only; no payment or certificate is available through this site.'],
        ['Contact', 'For questions about these terms, email hello@joduskills.com. The legal business identity, governing-law details, and formal dispute process still need to be confirmed before public registration opens.'],
      ],
    },
    refund: {
      title: 'Refund policy',
      summary: 'JoduSkills is not currently accepting online payments. Live checkout and paid internship enrollment are disabled.',
      sections: [
        ['No current purchases', 'No payment is processed through this website, and program prices shown on the site do not create an enrollment or payment obligation.'],
        ['Before payments launch', 'JoduSkills will publish confirmed payment, cancellation, and refund terms before enabling checkout. For questions, email hello@joduskills.com.'],
      ],
    },
  }[type]
  if (policies) return <div className="container page-wrap narrow-page"><section className="page-intro"><span className="eyebrow">JoduSkills · Information</span><h1>{policies.title}</h1><p>{policies.summary}</p></section><article className="policy-card"><ShieldCheck size={23} /><div>{policies.sections.map(([heading, text]) => <section key={heading}><h2>{heading}</h2><p>{text}</p></section>)}<Link className="text-link" to="/contact">Questions? Contact us <ArrowRight size={14} /></Link></div></article></div>

  return <div className="container page-wrap"><section className="page-intro"><span className="eyebrow">Explore learning paths</span><h1>Start learning today.</h1><p>Find a course that fits where you want to go next.</p></section><div className="course-grid">{courses.slice(0, 3).map((course) => <CourseCard key={course.slug} course={course} />)}</div></div>
}
