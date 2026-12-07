import { Link } from 'react-router-dom'

export default function ButtonLink({ to, variant = 'primary', children, className = '', ...props }) {
  return (
    <Link className={`button button-${variant} ${className}`} to={to} {...props}>
      {children}
    </Link>
  )
}
