"use client";

import React, { useState, useRef, useEffect } from 'react';

export default function SofiaChat() {
  const [messages, setMessages] = useState<{role: string, text: string}[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Auto scroll down automatically when streams update
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const sendMessage = async () => {
    if (!input.trim()) return;
    
    const userMsg = input.trim();
    setMessages(prev => [...prev, { role: 'user', text: userMsg }]);
    setInput('');
    setIsTyping(true);

    const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

    try {
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: userMsg })
      });

      if (!response.body) throw new Error("ReadableStream no está soportado en este browser.");

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      
      let botResponse = "";
      setMessages(prev => [...prev, { role: 'bot', text: '' }]);

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        botResponse += chunk;

        setMessages(prev => {
          const newMessages = [...prev];
          newMessages[newMessages.length - 1].text = botResponse;
          return newMessages;
        });
      }
    } catch (error) {
      console.error("Error contactando al servidor SSE (Sofia Brain)", error);
      setMessages(prev => [...prev, { role: 'bot', text: 'Error interno conectando con el núcleo cognitivo de SOFIA.' }]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-[#0d0d0f] border border-gray-800 rounded-xl overflow-hidden shadow-2xl font-sans text-sm">
      {/* Header Bar */}
      <div className="p-4 bg-gray-900 border-b border-gray-800 flex items-center justify-between">
        <h3 className="text-gray-100 font-semibold tracking-wide flex items-center gap-2">
          Terminal Cognitiva 
          <span className="text-xs px-2 py-0.5 rounded-full bg-blue-900/30 text-blue-400 border border-blue-800/50">SOFIA IA</span>
        </h3>
        <span className="flex h-3 w-3">
          <span className="animate-ping absolute inline-flex h-3 w-3 rounded-full bg-emerald-500 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-600"></span>
        </span>
      </div>

      {/* Message History Block */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 text-gray-300">
        {messages.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-600 italic text-center px-4">
            Terminal inicializada. Esperando secuencias de input para procesar...
          </div>
        ) : (
          messages.map((msg, index) => (
            <div key={index} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`p-3 rounded-lg max-w-[85%] ${msg.role === 'user' ? 'bg-blue-600/10 text-blue-100 border border-blue-500/20' : 'bg-gray-800/50 border border-gray-700/50'}`}>
                <span className="whitespace-pre-wrap">{msg.text}</span>
              </div>
            </div>
          ))
        )}
        {isTyping && (
           <div className="flex justify-start">
              <div className="p-3 rounded-lg max-w-[85%] bg-gray-800/20 border border-gray-700/20">
                <div className="flex gap-1">
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce"></div>
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce delay-100"></div>
                  <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce delay-200"></div>
                </div>
              </div>
           </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Action Panel */}
      <div className="p-4 border-t border-gray-800 bg-gray-900 relative">
        <div className="flex gap-2">
          <input 
            type="text" 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            placeholder="Pregunta o instruye a Sofia IA..."
            className="flex-1 bg-[#151518] text-gray-200 border border-gray-800 p-3 rounded-lg focus:outline-none focus:border-blue-500/50 focus:bg-[#1a1a1e] transition-all"
          />
          <button 
            onClick={sendMessage}
            disabled={isTyping}
            className="bg-blue-600 hover:bg-blue-500 text-white px-5 rounded-lg font-medium transition-colors disabled:opacity-50 tracking-wider shadow-[0_0_15px_rgba(37,99,235,0.2)]"
          >
            SEND
          </button>
        </div>
      </div>
    </div>
  );
}
