import {
  Button, ConfirmDialog, ErrorState, ROUTES_AREA, SIDEBAR_NAV_AREA, Skeleton, fmtDateTime, useMutation, useQuery
} from '@hermes/plugin-sdk'
import { useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const PATH = '/rabbit-r1'
// A code works for two minutes. Replace it before that, so the one on screen always scans.
const QR_MS = 100_000
// Hermes ships only the utility classes it uses itself, so sizes and gaps are set here.
const QR = { background: '#fff', borderRadius: 12, height: 288, width: 288 }
const column = gap => ({ display: 'flex', flexDirection: 'column', gap })

function Code({ rest, devices }) {
  const [round, setRound] = useState(0)
  const [scanned, setScanned] = useState(null)
  const known = id => devices.some(device => device.id === id)
  const again = () => { setScanned(null); setRound(round + 1) }
  const qr = useQuery({
    queryKey: ['hermes-r1', 'qr', round],
    queryFn: () => rest('/qr', { method: 'POST' }),
    gcTime: 0,
    refetchInterval: QR_MS,
    refetchOnWindowFocus: true,
    retry: false,
    staleTime: QR_MS
  })

  if (scanned && !known(scanned)) again()
  else if (!scanned && known(qr.data?.id)) setScanned(qr.data.id)
  if (scanned) {
    return jsxs('div', {
      style: { ...column(12), alignItems: 'flex-start' },
      children: [
        jsx('p', { className: 'text-base font-medium', role: 'status', children: 'R1 connected' }),
        jsx('p', { className: 'text-sm text-muted-foreground', children: 'Your bots are on its screen now.' }),
        jsx(Button, { onClick: again, variant: 'outline', children: 'Connect another R1' })
      ]
    })
  }
  if (qr.error) {
    return jsx(ErrorState, {
      title: 'No QR code',
      description: qr.error.message,
      children: jsx(Button, { onClick: () => void qr.refetch(), variant: 'outline', children: 'Try again' })
    })
  }

  return jsxs('div', {
    style: { alignItems: 'center', display: 'flex', flexWrap: 'wrap', gap: 32 },
    children: [
      qr.data
        ? jsx('img', {
            alt: 'QR code for the R1',
            src: `data:image/svg+xml,${encodeURIComponent(qr.data.svg)}`,
            style: QR
          })
        : jsx(Skeleton, { style: { height: QR.height, width: QR.width } }),
      jsxs('ol', {
        className: 'text-sm',
        style: { ...column(10), listStyle: 'decimal', maxWidth: 280, paddingLeft: 20 },
        children: [
          jsx('li', { children: 'On the R1, press Connect. Join Wi-Fi if it asks.' }),
          jsx('li', { children: 'Allow the camera and point it at this code.' }),
          jsx('li', { children: 'Check the address on the R1 and confirm it.' })
        ]
      })
    ]
  })
}

function Page({ rest }) {
  const devices = useQuery({
    queryKey: ['hermes-r1', 'devices'],
    queryFn: () => rest('/devices'),
    refetchInterval: 3_000
  })
  const disconnect = useMutation({
    mutationFn: id => rest(`/devices/${id}`, { method: 'DELETE' }),
    onSuccess: () => devices.refetch()
  })
  const [leaving, setLeaving] = useState(null)
  const list = devices.data ?? []

  return jsxs('div', {
    style: { ...column(32), height: '100%', margin: '0 auto', maxWidth: 672, overflowY: 'auto', padding: 24, width: '100%' },
    children: [
      jsxs('header', {
        children: [
          jsx('h1', { className: 'text-lg font-semibold', children: 'Rabbit R1' }),
          jsx('p', {
            className: 'text-sm text-muted-foreground',
            children: 'A connected R1 acts as you: it sees your chats and talks to your bots.'
          })
        ]
      }),
      jsx(Code, { devices: list, rest }),
      list.length > 0 && jsxs('section', {
        children: [
          jsx('h2', { className: 'text-sm font-medium', children: 'Connected' }),
          jsx('ul', {
            children: list.map(device => jsxs('li', {
              className: 'text-sm',
              style: { alignItems: 'center', display: 'flex', justifyContent: 'space-between', padding: '8px 0' },
              children: [
                jsx('span', { children: `R1, since ${fmtDateTime.format(device.connected * 1000)}` }),
                jsx(Button, { onClick: () => setLeaving(device.id), size: 'sm', variant: 'outline', children: 'Disconnect' })
              ]
            }, device.id))
          })
        ]
      }),
      jsx(ConfirmDialog, {
        confirmLabel: 'Disconnect',
        description: 'It loses access right away. To use it again, scan a new code.',
        destructive: true,
        onClose: () => setLeaving(null),
        onConfirm: () => disconnect.mutateAsync(leaving),
        open: leaving !== null,
        title: 'Disconnect this R1?'
      })
    ]
  })
}

export default {
  id: 'hermes-r1',
  name: 'Rabbit R1',
  register(ctx) {
    ctx.registerMany([
      { id: 'page', area: ROUTES_AREA, data: { path: PATH }, render: () => jsx(Page, { rest: ctx.rest }) },
      { id: 'nav', area: SIDEBAR_NAV_AREA, data: { path: PATH, label: 'Rabbit R1', codicon: 'device-mobile' } }
    ])
  }
}
