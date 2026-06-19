export default function TranscriptBox({ transcript, isListening }) {
  if (!transcript && !isListening) return null

  return (
    <div style={{
      background: '#f0f9ff',
      border: '2px solid #bae6fd',
      borderRadius: 16,
      padding: '12px 20px',
      marginBottom: 16,
    }}>
      <p style={{ margin: 0, fontSize: 13, color: '#0369a1', fontWeight: 600 }}>
        Bạn nói:
      </p>
      <p style={{ margin: '4px 0 0', fontSize: 17, color: '#0c4a6e', minHeight: 28 }}>
        {transcript || <span style={{ color: '#94a3b8', fontStyle: 'italic' }}>Đang nghe...</span>}
      </p>
    </div>
  )
}
