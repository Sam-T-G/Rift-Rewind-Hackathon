import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Rift Rewind',
  description: 'AI-powered League of Legends recap and coaching',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}

