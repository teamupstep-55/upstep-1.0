import { Link } from 'react-router-dom'
import { useSite } from '../auth'

export function Brand({ light }) {
  const { company_name } = useSite()
  return (
    <Link to="/" className="brand" aria-label={`${company_name} home`}>
      <img src="/icons/icon-192.png?v=2" width="30" height="30" alt="" style={{ flex: 'none' }} />
      <span>{company_name}</span>
    </Link>
  )
}
