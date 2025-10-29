import React from "react";
import ImageGenerator from "./components/ImageGenerator";
import ChatBox from "./components/ChatBox";

export default function App() {
  return (
    <div className="container">
      <h1>🎨 AI Image Generator</h1>
      <div className="grid">
        <div className="card">
          <ImageGenerator />
        </div>
        <div className="card">
          <ChatBox />
        </div>
      </div>
    </div>
  );
}