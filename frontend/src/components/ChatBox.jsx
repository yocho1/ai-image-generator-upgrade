import React, { useState } from "react";
import axios from "axios";

const BACKEND = "http://127.0.0.1:5000";

export default function ChatBox() {
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(false);

  const send = async () => {
    if (!message.trim()) return;
    setLoading(true);
    setReply("");
    try {
      const res = await axios.post(`${BACKEND}/chat`, { message });
      setReply(res.data.reply || JSON.stringify(res.data));
    } catch (err) {
      setReply(err.response?.data || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h3>Chat with AI</h3>
      <textarea value={message} onChange={(e) => setMessage(e.target.value)} />
      <button onClick={send} disabled={loading}>{loading ? "Thinking..." : "Send"}</button>
      <pre className="result">{reply}</pre>
    </div>
  );
}