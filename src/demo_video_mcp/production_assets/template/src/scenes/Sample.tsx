import React from 'react';
import {Sequence} from 'remotion';
import {C, FPS} from '../theme';
import {Highlight, Line, ProductWindow, SceneTitle, Stage, lineFrames} from '../ds';

/* Sample scene: title card, then a drawn product screen with a zoom, a highlight and two narration lines.
   Line times are derived from voice length (or the estimate before audio exists), not typed frame numbers. */

const L1 = {id: 'sample-1', text: 'This is the order screen of Sample product.'};
const L2 = {id: 'sample-2', text: 'The total is shown here, so you can check it before paying.'};

const TITLE = Math.round(2.5 * FPS);
const GAP = Math.round(0.3 * FPS);
const L1_IN = TITLE + Math.round(0.5 * FPS);
const L2_IN = L1_IN + lineFrames(L1.id, L1.text) + GAP;
const TOTAL_RECT = {x: 1180, y: 700, w: 520, h: 140};

/** Scene length: ends 1s after the last caption. */
export const SAMPLE_DURATION = Math.max(10 * FPS, L2_IN + lineFrames(L2.id, L2.text) + FPS);

const Row: React.FC<{y: number; name: string; price: string}> = ({y, name, price}) => (
  <div style={{position: 'absolute', left: 120, right: 120, top: y, height: 120, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 40px', background: C.paper, borderRadius: 16, fontSize: 40, color: C.ink}}>
    <span>{name}</span>
    <span style={{fontWeight: 600}}>{price}</span>
  </div>
);

/** Drawn stand-in for a recording: 1920x1080 product coordinates, no external assets. */
const FakeScreen: React.FC = () => (
  <div style={{position: 'absolute', inset: 0, background: C.bg}}>
    <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 110, background: C.ink, color: C.text, fontSize: 44, fontWeight: 600, display: 'flex', alignItems: 'center', padding: '0 120px'}}>Sample product</div>
    <div style={{position: 'absolute', left: 120, top: 160, fontSize: 56, fontWeight: 600, color: C.ink}}>Order</div>
    <Row y={270} name="Item A" price="12,000" />
    <Row y={420} name="Item B" price="8,500" />
    <Row y={570} name="Item C" price="4,200" />
    <div style={{position: 'absolute', left: 1180, top: 700, width: 520, height: 140, background: C.paper, borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 40px', fontSize: 44, color: C.ink}}>
      <span>Total</span>
      <span style={{fontWeight: 700}}>24,700</span>
    </div>
    <div style={{position: 'absolute', left: 1180, top: 880, width: 520, height: 96, background: C.brand, color: '#fff', borderRadius: 16, fontSize: 40, fontWeight: 600, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>Pay</div>
  </div>
);

export const Sample: React.FC = () => (
  <Stage surface="light">
    <Sequence from={0} durationInFrames={TITLE}>
      <SceneTitle no={1} lines={['Sample product', 'Order screen']} duration={TITLE} />
    </Sequence>
    <Sequence from={TITLE}>
      <ProductWindow
        content={<FakeScreen />}
        shots={[
          {at: 0, view: 'full'},
          {at: L2_IN - TITLE - 6, view: {x: 960, y: 540, w: 960, h: 540}},
        ]}
      >
        <Highlight rect={TOTAL_RECT} inAt={L2_IN - TITLE} />
      </ProductWindow>
    </Sequence>
    <Line {...L1} inAt={L1_IN} />
    <Line {...L2} inAt={L2_IN} />
  </Stage>
);
