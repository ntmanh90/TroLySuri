import { useState } from 'react'

// Accepts either a single videoId or a full embedUrl (for playlists)
export default function YouTubePlayer({ videoId, embedUrl, onStop, onClose }) {
  const [embedError, setEmbedError] = useState(false)

  const src = embedUrl
    ? embedUrl
    : videoId
      ? `https://www.youtube.com/embed/${videoId}?autoplay=1`
      : null

  if (!src) return null

  return (
    <div style={{
      background: '#1e1b4b',
      borderRadius: 16,
      padding: 16,
      marginBottom: 16,
    }}>
      {embedError ? (
        <div style={{ textAlign: 'center', padding: '20px 0' }}>
          <p style={{ color: '#fbbf24', fontSize: 16, margin: '0 0 12px' }}>
            😔 Video này không xem được, bạn hãy chọn video khác.
          </p>
          <button
            onClick={() => { setEmbedError(false); (onStop || onClose)?.call() }}
            style={{
              background: '#f59e0b',
              color: '#fff',
              border: 'none',
              borderRadius: 10,
              padding: '8px 20px',
              fontSize: 14,
              cursor: 'pointer',
            }}
          >
            Đóng
          </button>
        </div>
      ) : (
        <>
          <iframe
            key={src}
            src={src}
            width="100%"
            height="315"
            allow="autoplay; encrypted-media"
            allowFullScreen
            style={{ borderRadius: 10, border: 'none', display: 'block' }}
            onError={() => setEmbedError(true)}
          />
          <button
            onClick={() => { setEmbedError(false); (onStop || onClose)?.call() }}
            style={{
              marginTop: 10,
              background: '#ef4444',
              color: '#fff',
              border: 'none',
              borderRadius: 10,
              padding: '8px 20px',
              fontSize: 14,
              cursor: 'pointer',
              width: '100%',
            }}
          >
            ⏹ Dừng video
          </button>
        </>
      )}
    </div>
  )
}
