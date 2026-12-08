import { Link } from 'react-router-dom'
import { useSite } from '../auth'

export function Brand({ light }) {
  const { company_name } = useSite()
  return (
    <Link to="/" className="brand" aria-label={`${company_name} home`}>
      <svg width="30" height="30" viewBox="0 0 512 512" aria-hidden="true">
        <defs><linearGradient id="us-logo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#4338ca" /><stop offset="1" stopColor="#0e9aa7" /></linearGradient></defs>
        <rect width="512" height="512" rx="112" fill="url(#us-logo)" />
        <path fill="#fff" d="M112 318h80v82h-80zM216 258h80v142h-80zM320 198h80v202h-80z" />
        <path fill="#ffb82e" d="M360 88l52 72H308z" />
      </svg>
      <span>{company_name}</span>
    </Link>
  )
}
