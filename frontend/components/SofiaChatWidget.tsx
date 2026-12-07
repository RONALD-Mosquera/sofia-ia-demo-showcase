"use client";

import React, { useState } from 'react';
import SofiaChat from './SofiaChat';

export default function SofiaChatWidget() {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      {/* Floating Action Button (FAB) */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 z-50 flex items-center justify-center p-4 rounded-full bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_20px_rgba(37,99,235,0.4)] transition-transform hover:scale-105 active:scale-95 duration-200"
        aria-label="Toggle Sofia IA Chat"
      >
        {isOpen ? (
          // Cerrar Ikono
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path>
          </svg>
        ) : (
          // Bot/Mensaje Ikono
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"></path>
          </svg>
        )}
      </button>

      {/* Floating Modal Drawer */}
      {isOpen && (
        <div className="fixed bottom-24 right-6 sm:right-6 z-50 w-[calc(100vw-3rem)] sm:w-[400px] h-[60vh] max-h-[600px] flex flex-col shadow-2xl rounded-xl overflow-hidden animate-in fade-in slide-in-from-bottom-4 duration-200">
          <SofiaChat />
        </div>
      )}
    </>
  );
}
