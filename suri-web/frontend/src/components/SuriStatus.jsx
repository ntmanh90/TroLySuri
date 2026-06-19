const STATUS_CONFIG = {
  idle:       { emoji: '😊', label: 'Đang chờ...', color: '#6c757d' },
  listening:  { emoji: '👂', label: 'Đang nghe...', color: '#28a745' },
  processing: { emoji: '🤔', label: 'Suri đang suy nghĩ...', color: '#fd7e14' },
  speaking:   { emoji: '🗣️', label: 'Suri đang trả lời...', color: '#007bff' },
  playing:    { emoji: '▶️', label: 'Đang phát video...', color: '#e83e8c' },
  error:      { emoji: '😅', label: 'Có lỗi xảy ra', color: '#dc3545' },
}

export default function SuriStatus({ status }) {
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.idle

  return (
    <div style={{ textAlign: 'center', marginBottom: 16 }}>
      <span style={{ fontSize: 36 }}>{config.emoji}</span>
      <p style={{
        margin: '8px 0 0',
        fontSize: 18,
        fontWeight: 600,
        color: config.color,
      }}>
        {config.label}
      </p>
    </div>
  )
}
