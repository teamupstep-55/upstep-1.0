import { useState } from 'react'
import { Async, Empty, PageHead, useFetch } from '../../components/ui'
import { InternWorkspace } from '../public/Program'

export default function ProjectRepo() {
  const st = useFetch('/applicant/me/program')
  const [tab, setTab] = useState('day1')
  return (
    <Async state={st}>
      {(d) => !d?.dashboard ? (
        <>
          <PageHead title="Project & GitHub" sub="Day-1 repo link, daily progress calendar and final submission." />
          <div className="box"><Empty title="No active project workspace yet">Ask your mentor or admin if your internship record is not linked yet.</Empty></div>
        </>
      ) : (
        <>
          <div className="tabs" role="tablist">
            {[['day1', 'Day 1 · GitHub Setup'], ['weekly', 'Weekly Tasks & GitHub'], ['mentor', 'Message Mentor'], ['submit', 'Final Submission'], ['help', 'Help & Support']].map(([k, l]) => (
              <button key={k} type="button" className={`tab ${tab === k ? 'on' : ''}`} onClick={() => setTab(k)}>{l}</button>
            ))}
          </div>
          <InternWorkspace base="/applicant/me" data={d} reload={st.reload} tab={tab} setTab={setTab} />
        </>
      )}
    </Async>
  )
}
