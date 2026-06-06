import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getVideos, updateTags } from '../lib/api'

const HOOK_TYPES = ['question', 'how-to', 'story', 'shock', 'none']
const FORMATS = ['talking-head', 'voiceover', 'screen-record', 'pov', 'duet']
const SOUND_TYPES = ['trending', 'original', 'random']

export default function VideoLibrary({ userId }: { userId: string }) {
  const [sortBy, setSortBy] = useState<'completion_rate' | 'views' | 'follows_gained' | 'published_at'>('published_at')
  const [editing, setEditing] = useState<string | null>(null)
  const qc = useQueryClient()

  const { data: videos, isLoading } = useQuery({ queryKey: ['videos', userId], queryFn: () => getVideos(userId) })

  const tagMutation = useMutation({
    mutationFn: ({ videoId, tags }: { videoId: string; tags: object }) => updateTags(videoId, tags),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['videos', userId] })
      qc.invalidateQueries({ queryKey: ['content-dna', userId] })
      setEditing(null)
    },
  })

  if (isLoading) return <div style={s.loading}>Loading videos...</div>
  if (!videos?.length) return <div style={s.loading}>No videos found — sync your TikTok data first.</div>

  const sorted = [...videos].sort((a, b) => {
    if (sortBy === 'published_at') return new Date(b.published_at).getTime() - new Date(a.published_at).getTime()
    const aVal = a.metrics?.[sortBy] ?? 0
    const bVal = b.metrics?.[sortBy] ?? 0
    return bVal - aVal
  })

  return (
    <div>
      <div style={s.toolbar}>
        <span style={s.count}>{videos.length} videos</span>
        <div style={s.sortRow}>
          <span style={s.sortLabel}>Sort by</span>
          {(['published_at', 'completion_rate', 'views', 'follows_gained'] as const).map(k => (
            <button key={k} style={{ ...s.sortBtn, ...(sortBy === k ? s.sortBtnActive : {}) }} onClick={() => setSortBy(k)}>
              {k === 'published_at' ? 'Date' : k === 'completion_rate' ? 'Completion' : k === 'views' ? 'Views' : 'Follows'}
            </button>
          ))}
        </div>
      </div>

      <div style={s.tableWrap}>
        <table style={s.table}>
          <thead>
            <tr>
              {['Video', 'Published', 'Duration', 'Completion', 'Views', 'Follows', 'Tags', ''].map(h => (
                <th key={h} style={s.th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sorted.map((v: any) => (
              <>
                <tr key={v.id} style={s.tr}>
                  <td style={s.tdTitle}>{v.title || 'Untitled'}</td>
                  <td style={s.td}>{v.published_at ? new Date(v.published_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) : '—'}</td>
                  <td style={s.td}>{v.duration ? `${v.duration}s` : '—'}</td>
                  <td style={s.td}>{v.metrics?.completion_rate ? `${(v.metrics.completion_rate * 100).toFixed(0)}%` : '—'}</td>
                  <td style={s.td}>{v.metrics?.views?.toLocaleString() ?? '—'}</td>
                  <td style={s.td}>{v.metrics?.follows_gained ?? '—'}</td>
                  <td style={s.td}>
                    {v.tags?.hook_type ? (
                      <div style={s.tagRow}>
                        {v.tags.hook_type && <span style={s.tag}>{v.tags.hook_type}</span>}
                        {v.tags.format && <span style={s.tag}>{v.tags.format}</span>}
                        {v.tags.sound_type && <span style={s.tag}>{v.tags.sound_type}</span>}
                      </div>
                    ) : <span style={s.noTag}>untagged</span>}
                  </td>
                  <td style={s.td}>
                    <button style={s.editBtn} onClick={() => setEditing(editing === v.id ? null : v.id)}>
                      {editing === v.id ? 'cancel' : 'tag'}
                    </button>
                  </td>
                </tr>
                {editing === v.id && (
                  <tr key={`${v.id}-edit`}>
                    <td colSpan={8} style={s.editRow}>
                      <TagEditor video={v} onSave={(tags) => tagMutation.mutate({ videoId: v.id, tags })} />
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function TagEditor({ video, onSave }: { video: any; onSave: (tags: object) => void }) {
  const [tags, setTags] = useState({
    hook_type: video.tags?.hook_type ?? '',
    format: video.tags?.format ?? '',
    sound_type: video.tags?.sound_type ?? '',
  })

  return (
    <div style={s.tagEditor}>
      <div style={s.tagEditorRow}>
        <div style={s.tagField}>
          <label style={s.tagFieldLabel}>Hook type</label>
          <select style={s.select} value={tags.hook_type} onChange={e => setTags({ ...tags, hook_type: e.target.value })}>
            <option value="">— select —</option>
            {HOOK_TYPES.map(t => <option key={t}>{t}</option>)}
          </select>
        </div>
        <div style={s.tagField}>
          <label style={s.tagFieldLabel}>Format</label>
          <select style={s.select} value={tags.format} onChange={e => setTags({ ...tags, format: e.target.value })}>
            <option value="">— select —</option>
            {FORMATS.map(t => <option key={t}>{t}</option>)}
          </select>
        </div>
        <div style={s.tagField}>
          <label style={s.tagFieldLabel}>Sound type</label>
          <select style={s.select} value={tags.sound_type} onChange={e => setTags({ ...tags, sound_type: e.target.value })}>
            <option value="">— select —</option>
            {SOUND_TYPES.map(t => <option key={t}>{t}</option>)}
          </select>
        </div>
        <button style={s.saveBtn} onClick={() => onSave(tags)}>Save tags</button>
      </div>
    </div>
  )
}

const s: Record<string, React.CSSProperties> = {
  loading: { padding: '40px', textAlign: 'center', color: '#737066' },
  toolbar: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' },
  count: { fontSize: '13px', color: '#737066' },
  sortRow: { display: 'flex', alignItems: 'center', gap: '4px' },
  sortLabel: { fontSize: '12px', color: '#737066', marginRight: '4px' },
  sortBtn: { fontSize: '12px', padding: '4px 10px', border: '1px solid #e8e8e4', borderRadius: '6px', background: '#fff', color: '#737066' },
  sortBtnActive: { background: '#1a1a18', color: '#fff', borderColor: '#1a1a18' },
  tableWrap: { background: '#fff', border: '1px solid #e8e8e4', borderRadius: '10px', overflow: 'hidden' },
  table: { width: '100%', borderCollapse: 'collapse' },
  th: { fontSize: '11px', fontWeight: '500', color: '#737066', textTransform: 'uppercase', letterSpacing: '0.04em', padding: '10px 12px', borderBottom: '1px solid #e8e8e4', textAlign: 'left', background: '#fafaf8' },
  tr: { borderBottom: '1px solid #f0f0ec' },
  td: { fontSize: '13px', padding: '10px 12px', color: '#737066' },
  tdTitle: { fontSize: '13px', padding: '10px 12px', color: '#1a1a18', fontWeight: '500', maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  tagRow: { display: 'flex', gap: '4px', flexWrap: 'wrap' },
  tag: { fontSize: '11px', background: '#f0f0ec', padding: '2px 6px', borderRadius: '20px', color: '#737066' },
  noTag: { fontSize: '11px', color: '#b4b2a9' },
  editBtn: { fontSize: '11px', padding: '3px 8px', border: '1px solid #e8e8e4', borderRadius: '6px', background: '#fff', color: '#737066' },
  editRow: { padding: '0', background: '#fafaf8', borderBottom: '1px solid #e8e8e4' },
  tagEditor: { padding: '12px 14px' },
  tagEditorRow: { display: 'flex', gap: '12px', alignItems: 'flex-end' },
  tagField: { display: 'flex', flexDirection: 'column', gap: '4px' },
  tagFieldLabel: { fontSize: '11px', color: '#737066', fontWeight: '500' },
  select: { fontSize: '13px', padding: '6px 10px', border: '1px solid #e8e8e4', borderRadius: '6px', background: '#fff' },
  saveBtn: { fontSize: '12px', padding: '7px 14px', border: 'none', borderRadius: '6px', background: '#1a1a18', color: '#fff', fontWeight: '500' },
}
