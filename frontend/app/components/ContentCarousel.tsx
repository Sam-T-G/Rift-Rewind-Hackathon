'use client'

import { useState } from 'react'

interface ContentCarouselProps {
  items: string[]
  labels?: string[]
  title: string
  type: 'quip' | 'tip'
}

export default function ContentCarousel({ items, labels, title, type }: ContentCarouselProps) {
  const [currentIndex, setCurrentIndex] = useState(0)
  
  const next = () => {
    setCurrentIndex((prev) => (prev + 1) % items.length)
  }
  
  const prev = () => {
    setCurrentIndex((prev) => (prev - 1 + items.length) % items.length)
  }
  
  const goTo = (index: number) => {
    setCurrentIndex(index)
  }
  
  const currentLabel = labels && labels[currentIndex] ? labels[currentIndex] : undefined
  
  return (
    <div className="bg-bg-secondary rounded-xl p-6 relative">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-accent text-xl font-bold">{title}</h3>
        <div className="text-text-secondary text-sm">
          {currentIndex + 1} / {items.length}
        </div>
      </div>
      
      {/* Current label/focus area */}
      {currentLabel && (
        <div className="mb-2">
          <span className="inline-block px-3 py-1 bg-bg-tertiary text-accent text-xs rounded-full font-semibold uppercase tracking-wide">
            {currentLabel}
          </span>
        </div>
      )}
      
      {/* Content */}
      <div className="mb-6 min-h-[80px] flex items-center">
        <p className={`text-base leading-relaxed ${
          type === 'quip' 
            ? 'text-accent-secondary italic' 
            : 'text-success'
        }`}>
          {items[currentIndex]}
        </p>
      </div>
      
      {/* Navigation */}
      <div className="flex items-center justify-between">
        <button
          onClick={prev}
          className="px-4 py-2 bg-bg-tertiary text-text-primary rounded-lg text-sm font-semibold hover:bg-accent hover:text-bg-primary transition-all disabled:opacity-30 disabled:cursor-not-allowed"
          disabled={items.length <= 1}
        >
          ← Previous
        </button>
        
        {/* Dots */}
        <div className="flex gap-2">
          {items.map((_, idx) => (
            <button
              key={idx}
              onClick={() => goTo(idx)}
              className={`w-2 h-2 rounded-full transition-all ${
                idx === currentIndex 
                  ? 'bg-accent w-6' 
                  : 'bg-bg-tertiary hover:bg-text-secondary'
              }`}
              aria-label={`Go to item ${idx + 1}`}
            />
          ))}
        </div>
        
        <button
          onClick={next}
          className="px-4 py-2 bg-bg-tertiary text-text-primary rounded-lg text-sm font-semibold hover:bg-accent hover:text-bg-primary transition-all disabled:opacity-30 disabled:cursor-not-allowed"
          disabled={items.length <= 1}
        >
          Next →
        </button>
      </div>
    </div>
  )
}


