"use client";

import { Square, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui";

/** A Vietnamese voice that works on the device itself: the text is not sent to a speech service. */
const localVoice = () => speechSynthesis.getVoices().find((v) => v.localService && v.lang.toLowerCase().startsWith("vi")) ?? null;

/** Reads the current step aloud, warnings first, for someone with both hands in the machine.
 *  Not shown where the device has no Vietnamese voice. */
export function ReadAloud({ text }: { text: string }) {
  const [voice, setVoice] = useState<SpeechSynthesisVoice | null>(null);
  const [reading, setReading] = useState(false);
  const current = useRef<SpeechSynthesisUtterance>(undefined);

  useEffect(() => {
    if (!("speechSynthesis" in window)) return;
    speechSynthesis.cancel(); // Chrome goes on reading after a reload
    const look = () => setVoice(localVoice()); // voices arrive late in Chrome
    look();
    speechSynthesis.addEventListener?.("voiceschanged", look);
    return () => {
      speechSynthesis.removeEventListener?.("voiceschanged", look);
      speechSynthesis.cancel();
    };
  }, [text]);

  if (!voice) return null;
  function toggle() {
    speechSynthesis.cancel();
    if (reading) return setReading(false);
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice;
    u.lang = voice!.lang;
    u.rate = 0.95;
    current.current = u;
    u.onend = u.onerror = () => current.current === u && setReading(false);
    speechSynthesis.speak(u);
    setReading(true);
  }
  const Icon = reading ? Square : Volume2;
  return (
    <Button variant="ghost" className="aloud" onClick={toggle}>
      <Icon aria-hidden /> {reading ? "Dừng đọc" : "Đọc to"}
    </Button>
  );
}
