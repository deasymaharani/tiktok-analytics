import { useEffect, useState } from 'react'
import { getLoginUrl, getMe, triggerSync } from './lib/api'
import ContentDNA from './pages/ContentDNA'
import GrowthStory from './pages/GrowthStory'
import VideoLibrary from './pages/VideoLibrary'

type Tab = 'content-dna' | 'growth-story' | 'library'

export default function App() {
  const [userId, setUserId] = useState<string | null>(null)
  const [user, setUser] = useState<any>(null)
  const [tab, setTab] = useState<Tab>('content-dna')
  const [syncing, setSyncing] = useState(false)

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const id = params.get('user_id')
    if (id) {
      setUserId(id)
      localStorage.setItem('user_id', id)
      window.history.replaceState({}, '', '/')
    } else {
      const stored = localStorage.getItem('user_id')
      if (stored) setUserId(stored)
    }
  }, [])

  useEffect(() => {
    if (userId) {
      getMe(userId).then(setUser).catch(() => {
        localStorage.removeItem('user_id')
        setUserId(null)
      })
    }
  }, [userId])

  const handleLogin = async () => {
    const url = await getLoginUrl()
    window.location.href = url
  }

  const handleSync = async () => {
    if (!userId) return
    setSyncing(true)
    await triggerSync(userId)
    setTimeout(() => setSyncing(false), 3000)
  }

  if (!userId || !user) {
    return (
      <div style={styles.loginWrap}>
        <div style={styles.loginCard}>
          <h1 style={styles.loginTitle}>TikTok Analytics</h1>
          <p style={styles.loginSub}>Deeper insights than TikTok gives you</p>
          <button style={styles.loginBtn} onClick={handleLogin}>
            Connect TikTok account
          </button>
        </div>
      </div>
    )
  }

  return (
    <div style={styles.layout}>
      <header style={styles.header}>
        <span style={styles.brand}>TikTok Analytics</span>
        <div style={styles.headerRight}>
          <span style={styles.userName}>@{user.display_name}</span>
          <button style={styles.syncBtn} onClick={handleSync} disabled={syncing}>
            {syncing ? 'Syncing...' : 'Sync data'}
          </button>
        </div>
      </header>

      <nav style={styles.nav}>
        {(['content-dna', 'growth-story', 'library'] as Tab[]).map(t => (
          <button
            key={t}
            style={{ ...styles.navTab, ...(tab === t ? styles.navTabActive : {}) }}
            onClick={() => setTab(t)}
          >
            {t === 'content-dna' ? 'Content DNA' : t === 'growth-story' ? 'Growth Story' : 'Video Library'}
          </button>
        ))}
      </nav>

      <main style={styles.main}>
        {tab === 'content-dna' && <ContentDNA userId={userId} />}
        {tab === 'growth-story' && <GrowthStory userId={userId} />}
        {tab === 'library' && <VideoLibrary userId={userId} />}
      </main>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  loginWrap: { display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh' },
  loginCard: { textAlign: 'center', padding: '40px', background: '#fff', borderRadius: '16px', border: '1px solid #e8e8e4' },
  loginTitle: { fontSize: '24px', fontWeight: '600', marginBottom: '8px' },
  loginSub: { color: '#737066', marginBottom: '24px' },
  loginBtn: { background: '#000', color: '#fff', border: 'none', borderRadius: '8px', padding: '12px 24px', fontSize: '14px', fontWeight: '500' },
  layout: { minHeight: '100vh', display: 'flex', flexDirection: 'column' },
  header: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 24px', height: '56px', background: '#fff', borderBottom: '1px solid #e8e8e4' },
  brand: { fontWeight: '600', fontSize: '15px' },
  headerRight: { display: 'flex', alignItems: 'center', gap: '12px' },
  userName: { fontSize: '13px', color: '#737066' },
  syncBtn: { fontSize: '12px', padding: '6px 14px', borderRadius: '6px', border: '1px solid #e8e8e4', background: '#fff' },
  nav: { display: 'flex', gap: '2px', padding: '12px 24px 0', background: '#fff', borderBottom: '1px solid #e8e8e4' },
  navTab: { fontSize: '13px', padding: '8px 16px', border: 'none', background: 'transparent', color: '#737066', borderBottom: '2px solid transparent', marginBottom: '-1px' },
  navTabActive: { color: '#1a1a18', fontWeight: '500', borderBottomColor: '#1a1a18' },
  main: { flex: 1, padding: '24px', maxWidth: '1100px', margin: '0 auto', width: '100%' },
}
