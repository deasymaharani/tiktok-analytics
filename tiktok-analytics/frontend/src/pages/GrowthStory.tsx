import { useQuery } from '@tanstack/react-query'
import { getGrowthStory, getSummary } from '../lib/api'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ScatterChart, Scatter, Cell } from 'recharts'

export default function GrowthStory({ userId }: { userId: string }) {
  const { data: growth, isLoading } = useQuery({ queryKey: ['growth', userId], queryFn: () => getGrowthStory(userId) })
  const { data: summary } = useQuery({ queryKey: ['summary', userId], queryFn: () => getSummary(userId) })

  if (isLoading) return <div style={s.loading}>Loading your growth story...</div>
  if (!growth) return <div style={s.loading}>No data yet — sync your TikTok data first.</div>

  const maxFollows = Math.max(...(growth.monthly_velocity?.map((m: any) => m.total_follows) ?? [1]))

  // build cumulative follows timeline
  let cumulative = 0
  const timelineData = growth.follows_timeline?.map((v: any, i: number) => {
    cumulative += (v.follows_gained || 0)
    return { ...v, cumulative, index: i + 1 }
  }) ?? []

  return (
    <div>
      <div style={s.metricGrid}>
        {[
          { label: 'Total follows gained', value: summary?.total_follows_gained ?? '—' },
          { label: 'Avg follows / video', value: summary?.avg_follows_per_video ?? '—' },
          { label: 'Videos published', value: summary?.video_count ?? '—' },
          { label: 'Total views', value: summary?.total_views ? `${(summary.total_views / 1000).toFixed(1)}k` : '—' },
        ].map(m => (
          <div key={m.label} style={s.metricCard}>
            <div style={s.metricLabel}>{m.label}</div>
            <div style={s.metricValue}>{m.value}</div>
          </div>
        ))}
      </div>

      {timelineData.length > 0 && (
        <div style={s.card}>
          <div style={s.cardTitle}>Cumulative follows over time</div>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={timelineData} margin={{ left: 0, right: 16, top: 4, bottom: 4 }}>
              <XAxis dataKey="index" tick={{ fontSize: 11 }} label={{ value: 'Video #', position: 'insideBottom', offset: -2, fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: any) => [`+${v}`, 'Cumulative follows']} />
              <Line type="monotone" dataKey="cumulative" stroke="#1D9E75" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <div style={s.twoCol}>
        <div style={s.card}>
          <div style={s.cardTitle}>Top follow-driving videos</div>
          {growth.top_follow_videos?.length ? growth.top_follow_videos.map((v: any, i: number) => (
            <div key={v.id} style={s.videoRow}>
              <div style={s.rank}>{i + 1}</div>
              <div style={{ flex: 1 }}>
                <div style={s.videoTitle}>{v.title || 'Untitled'}</div>
                <div style={s.videoMeta}>
                  {v.hook_type && <span style={s.tag}>{v.hook_type}</span>}
                  {v.format && <span style={s.tag}>{v.format}</span>}
                </div>
              </div>
              <span style={s.statGreen}>+{v.follows_gained}</span>
            </div>
          )) : <div style={s.empty}>Sync data to see your top videos</div>}
        </div>

        <div style={s.card}>
          <div style={s.cardTitle}>Monthly growth velocity</div>
          {growth.monthly_velocity?.map((m: any) => (
            <div key={m.month} style={s.velRow}>
              <span style={s.velLabel}>{m.month}</span>
              <div style={s.velTrack}>
                <div style={{ ...s.velBar, width: `${(m.total_follows / maxFollows) * 100}%` }} />
              </div>
              <span style={s.velVal}>+{m.total_follows}</span>
            </div>
          ))}
          {!growth.monthly_velocity?.length && <div style={s.empty}>No data yet</div>}
        </div>
      </div>

      {timelineData.length > 0 && (
        <div style={s.card}>
          <div style={s.cardTitle}>Follows per video over time</div>
          <ResponsiveContainer width="100%" height={140}>
            <ScatterChart margin={{ left: 0, right: 16, top: 4, bottom: 4 }}>
              <XAxis dataKey="index" name="Video #" tick={{ fontSize: 11 }} label={{ value: 'Video #', position: 'insideBottom', offset: -2, fontSize: 11 }} />
              <YAxis dataKey="follows_gained" name="Follows" tick={{ fontSize: 11 }} />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} formatter={(v: any, n: string) => [v, n]} />
              <Scatter data={timelineData}>
                {timelineData.map((d: any, i: number) => (
                  <Cell key={i} fill={d.follows_gained > 100 ? '#D85A30' : '#1D9E75'} />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
          <div style={s.legend}>
            <span style={{ ...s.legendDot, background: '#D85A30' }} /> spike video &nbsp;
            <span style={{ ...s.legendDot, background: '#1D9E75' }} /> regular video
          </div>
        </div>
      )}
    </div>
  )
}

const s: Record<string, React.CSSProperties> = {
  loading: { padding: '40px', textAlign: 'center', color: '#737066' },
  metricGrid: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px', marginBottom: '16px' },
  metricCard: { background: '#fff', border: '1px solid #e8e8e4', borderRadius: '10px', padding: '14px' },
  metricLabel: { fontSize: '11px', color: '#737066', marginBottom: '4px' },
  metricValue: { fontSize: '22px', fontWeight: '500' },
  twoCol: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '12px' },
  card: { background: '#fff', border: '1px solid #e8e8e4', borderRadius: '10px', padding: '16px', marginBottom: '12px' },
  cardTitle: { fontSize: '13px', fontWeight: '500', marginBottom: '14px' },
  empty: { fontSize: '13px', color: '#737066', padding: '12px 0', textAlign: 'center' },
  videoRow: { display: 'flex', alignItems: 'center', gap: '10px', padding: '8px 0', borderBottom: '1px solid #f0f0ec' },
  rank: { fontSize: '12px', fontWeight: '500', color: '#737066', width: '18px' },
  videoTitle: { fontSize: '13px', fontWeight: '500', marginBottom: '3px' },
  videoMeta: { display: 'flex', gap: '6px' },
  tag: { fontSize: '11px', background: '#f0f0ec', padding: '2px 8px', borderRadius: '20px', color: '#737066' },
  statGreen: { fontSize: '12px', color: '#085041', background: '#E1F5EE', padding: '2px 8px', borderRadius: '20px', flexShrink: 0 },
  velRow: { display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' },
  velLabel: { fontSize: '12px', color: '#737066', width: '64px', flexShrink: 0 },
  velTrack: { flex: 1, height: '6px', background: '#f0f0ec', borderRadius: '4px', overflow: 'hidden' },
  velBar: { height: '100%', background: '#1D9E75', borderRadius: '4px' },
  velVal: { fontSize: '12px', fontWeight: '500', width: '48px', textAlign: 'right' },
  legend: { fontSize: '11px', color: '#737066', marginTop: '8px', display: 'flex', alignItems: 'center', gap: '4px' },
  legendDot: { display: 'inline-block', width: '8px', height: '8px', borderRadius: '50' },
}
