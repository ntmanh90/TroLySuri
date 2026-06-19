export default function AnswerBox({ text, onReplay, isSpeaking }) {
  if (!text) return null

  return (
    <div style={{
      background: '#f0fdf4',
      border: '2px solid #bbf7d0',
      borderRadius: 16,
      padding: '12px 20px',
      marginBottom: 16,
    }}>
      <p style={{ margin: 0, fontSize: 13, color: '#15803d', fontWeight: 600 }}>
        Suri trả lời:
      </p>
      <p style={{ margin: '4px 0 12px', fontSize: 17, color: '#14532d' }}>
        {text}
      </p>
      {onReplay && (
        <button
          onClick={onReplay}
          disabled={isSpeaking}
          style={{
            background: isSpeaking ? '#86efac' : '#22c55e',
            color: '#fff',
            border: 'none',
            borderRadius: 10,
            padding: '6px 16px',
            fontSize: 14,
            cursor: isSpeaking ? 'not-allowed' : 'pointer',
          }}
        >
          {isSpeaking ? '🔊 Đang đọc...' : '🔁 Đọc lại'}
        </button>
      )}
    </div>
  )
}
