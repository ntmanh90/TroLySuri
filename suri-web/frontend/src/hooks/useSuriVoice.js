import { useCallback, useRef, useState } from "react";
import { useSpeechSynthesis } from "./useSpeechSynthesis";
import { getVoiceScripts } from "../api/learningApi";

// Cache scripts ở mức module — chỉ tải 1 lần cho cả app
let _scriptsCache = null;
let _scriptsPromise = null;

function loadScripts() {
  if (_scriptsCache) return Promise.resolve(_scriptsCache);
  if (!_scriptsPromise) {
    _scriptsPromise = getVoiceScripts()
      .then((data) => { _scriptsCache = data || {}; return _scriptsCache; })
      .catch(() => { _scriptsCache = {}; return _scriptsCache; });
  }
  return _scriptsPromise;
}

function pickVariant(node, session) {
  if (!node) return null;
  const variants = Array.isArray(node) ? node : (node[session] || []);
  if (!variants.length) return null;
  return variants[Math.floor(Math.random() * variants.length)];
}

function fill(text, vars) {
  let out = text;
  for (const [k, v] of Object.entries(vars || {})) {
    out = out.replaceAll(`{${k}}`, v == null ? "" : String(v));
  }
  return out;
}

export function useSuriVoice() {
  const { speak, stop } = useSpeechSynthesis();
  const [speaking, setSpeaking] = useState(false);
  const lastTextRef = useRef("");

  const sayText = useCallback((text) => {
    if (!text) return;
    lastTextRef.current = text;
    setSpeaking(true);
    speak(text, () => setSpeaking(false));
  }, [speak]);

  // say(event, vars?, session?) → bốc biến thể, điền biến, đọc
  const say = useCallback(async (event, vars = {}, session = null) => {
    const scripts = await loadScripts();
    const variant = pickVariant(scripts[event], session);
    if (!variant) return;
    sayText(fill(variant, vars));
  }, [sayText]);

  const replay = useCallback(() => {
    if (lastTextRef.current) sayText(lastTextRef.current);
  }, [sayText]);

  const stopVoice = useCallback(() => {
    stop();
    setSpeaking(false);
  }, [stop]);

  return { say, sayText, replay, stop: stopVoice, speaking };
}
