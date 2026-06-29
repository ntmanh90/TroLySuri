import { useCallback, useRef } from 'react'

export function useSpeechSynthesis() {
  const utteranceRef = useRef(null)

  const speak = useCallback((text, onEnd, opts = {}) => {
    if (!window.speechSynthesis) return

    window.speechSynthesis.cancel()

    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'vi-VN'
    utterance.rate = opts.rate ?? 1
    utterance.pitch = opts.pitch ?? 1
    utterance.volume = opts.volume ?? 1   // 0..1, mặc định tối đa

    // Ưu tiên voice tiếng Việt nếu có
    const voices = window.speechSynthesis.getVoices()
    const viVoice = voices.find(v => v.lang === 'vi-VN' || v.lang.startsWith('vi'))
    if (viVoice) utterance.voice = viVoice

    if (onEnd) utterance.onend = onEnd

    utteranceRef.current = utterance
    window.speechSynthesis.speak(utterance)
  }, [])

  const stop = useCallback(() => {
    window.speechSynthesis.cancel()
  }, [])

  const isSpeaking = () => window.speechSynthesis?.speaking ?? false

  return { speak, stop, isSpeaking }
}
