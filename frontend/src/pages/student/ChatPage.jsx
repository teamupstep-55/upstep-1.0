import Chat from '../../components/Chat'
import { PageHead } from '../../components/ui'
import { useAuth } from '../../auth'

export default function ChatPage() {
  const { user } = useAuth()
  return (
    <>
      <PageHead title="Chat" sub={user.role === 'student' ? 'Direct chat with your mentor.' : user.role === 'mentor' ? 'Direct chat with your assigned students.' : 'Talk with students and mentors.'} />
      <Chat />
    </>
  )
}
