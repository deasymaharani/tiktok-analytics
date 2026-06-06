import { useQuery } from '@tanstack/react-query'
import { getContentDna, getSummary } from '../lib/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const COLORS = ['#1D9E75', '#5DCAA5', '#9FE1CB', '#B4B2A9', '#D3D1C7']
const PURPLE = ['#7F77DD', '#AFA9EC', '#CECBF6', '#B4B2A9', '#D3D1C7']

export default function ContentDNA({ userId }: { userId: string }) {
  const { data: dna, isLoading } = useQuery({ queryKey: ['content-dna', userId], queryFn: () => getContentDna(userId) })
  const { data: summary } = useQuery({ queryKey: ['summary', userId], queryFn: () => getSummary(userId) })

  if (isLoading) return <div style={s.loading}>Loading your content patterns...</div>
  if (!dna) return <div style={s.loading}>No data yet — connect TikTok and sync.</div>

  return (
    <div>
      <div style={s.metricGrid}>
        {[
          { label: 'Videos published', value: summary?.video_count ?? '—' },
          { label: 'Avg completion rate', value: summary?.avg_completion_rate ? `${(summary.avg_completion_rate * 100).toFixed(0)}%` : '—' },
          { label: 'Avg follows / video', value: summary?.avg_follows_per_video ?? '—' },
          { label: 'Total views', value: summary?.total_views ? `${(summary.total_views / 1000).toFixed(1)}k` : '—' },
        ].map(m => (
          <div key={m.label} style={s.metricCard}>
            <div style={s.metricLabel}>{m.label}</div>
            <div style={s.metricValue}>{m.value}</div>
          </div>
        ))}
      </div>

      <div style={s.twoCol}>
        <ChartCard title="Completion rate by duration" data={dna.by_duration} dataKey="avg_completion_rate" nameKey="duration_bucket" colors={COLORS} pct />
        <ChartCard title="Completion rate by hook type" data={dna.by_hook_type} dataKey="avg_completion_rate" nameKey="hook_type" colors={PURPLE} pct />
      </div>

      <div style={s.twoCol}>
        <ChartCard title="Follows gained by format" data={dna.by_format} dataKey="avg_follows" nameKey="format" colors={COLORS} />
        <ChartCard title="Completion rate by sound type" data={dna.by_sound_type} dataKey="avg_completion_rate" nameKey="sound_type" colors={PURPLE} pct />
      </div>

      {dna.top_videos?.length > 0 && (
        <div style={s.card}>
          <div style={s.cardTitle}>Top performing videos</div>
          {dna.top_videos.map((v: any) => (
            <div key={v.id} style={s.videoRow}>
              <div style={{ flex: 1 }}>
                <div style={s.videoTitle}>{v.title || 'Untitled'}</div>
                <div style={s.videoMeta}>
                  {v.hook_type && <span style={s.tag}>{v.hook_type}</span>}
                  {v.format && <span style={s.tag}>{v.format}</span>}
                  {v.sound_type && <span style={s.tag}>{v.sound_type}</span>}
                </div>
              </div>
              <div style={s.videoStats}>
                <span style={s.statGreen}>{(v.completion_rate * 100).toFixed(0)}% CR</span>
                <span style={s.statGray}>{v.views?.toLocaleString()} views</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function ChartCard({ title, data, dataKey, nameKey, colors, pct }: any) {
  if (!data?.length) return (
    <div style={s.card}>
      <div style={s.cardTitle}>{title}</div>
      <div style={s.empty}>Tag your videos to see patterns here</div>
    </div>
  )
  return (
    <div style={s.card}>
      <div style={s.cardTitle}>{title}</div>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }}>
          <XAxis type="number" tickFormatter={v => pct ? `${(v * 100).toFixed(0)}%` : v} tick={{ fontSize: 11 }} />
          <YAxis type="category" dataKey={nameKey} tick={{ fontSize: 12 }} width={90} />
          <Tooltip formatter={(v: any) => pct ? `${(v * 100).toFixed(1)}%` : v} />
          <Bar dataKey={dataKey} radius={[0, 4, 4, 0]}>
            {data.map((_: any, i: number) => <Cell key={i} fill={colors[i % colors.length]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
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
  empty: { fontSize: '13px', color: '#737066', padding: '20px 0', textAlign: 'center' },
  videoRow: { display: 'flex', alignItems: 'flex-start', gap: '12px', padding: '10px 0', borderBottom: '1px solid #f0f0ec' },
  videoTitle: { fontSize: '13px', fontWeight: '500', marginBottom: '4px' },
  videoMeta: { display: 'flex', gap: '6px', flexWrap: 'wrap' },
  tag: { fontSize: '11px', background: '#f0f0ec', padding: '2px 8px', borderRadius: '20px', color: '#737066' },
  videoStats: { display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '4px', flexShrink: 0 },
  statGreen: { fontSize: '12px', color: '#085041', background: '#E1F5EE', padding: '2px 8px', borderRadius: '20px' },
  statGray: { fontSize: '11px', color: '#737066' },
}
