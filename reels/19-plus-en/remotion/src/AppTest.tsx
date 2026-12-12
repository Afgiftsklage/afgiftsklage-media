import React from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { drawApp, type AppState } from './app';
const STATES: AppState[] = [
  { mode: 'home', clock: '10.21', extra: 0 },
  { mode: 'home', clock: '08.40', extra: 0, sheet: 1, sheetCount: 1, tap: { x: 414, y: 620, k: 0.4 } },
  { mode: 'home', clock: '08.40', extra: 1, knob: 0.6 },
  { mode: 'in', clock: '08.40', extra: 1, inWhen: 'kl. 08.40' },
  { mode: 'home', clock: '10.21', extra: 0, ghost: 1 },
  { mode: 'in', clock: '10.21', extra: 0, inWhen: 'kl. 10.21' },
];
export const AppTest: React.FC = () => {
  const [urls, setUrls] = React.useState<string[]>([]);
  const [h] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900' }).then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`)))).then(() => {
      setUrls(STATES.map((s) => { const cv = document.createElement('canvas'); cv.width = 460; cv.height = 1000; drawApp(cv.getContext('2d')!, s); return cv.toDataURL(); }));
      continueRender(h);
    });
  }, [h]);
  return <AbsoluteFill style={{ background: '#333', flexDirection: 'row', flexWrap: 'wrap', gap: 10, padding: 10 }}>{urls.map((u, i) => <img key={i} src={u} style={{ width: 340, height: 740, borderRadius: 30 }} />)}</AbsoluteFill>;
};
