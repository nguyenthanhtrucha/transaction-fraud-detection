import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Icon } from '../components/index.js';
import AnimatedLogo from '../layout/AnimatedLogo.jsx';

// Landing page. Content and header items are unchanged. A light page with the
// console's lime accent; the product preview in the hero and the footer are the
// only dark surfaces, so the site reads as one product with the app.

const PIPELINE = [
  { no: '01', title: 'Giao dịch', body: 'Giao dịch vào hệ thống ở trạng thái chờ xử lý và được ghi nhận nguyên trạng.' },
  { no: '02', title: 'Kiểm tra & xử lý', body: 'Chuẩn hoá dữ liệu, đối chiếu khách hàng, tài khoản và bên đối tác.' },
  { no: '03', title: 'Đánh giá quy tắc', body: 'Bộ quy tắc TM và FRD chạy theo phiên bản đang hoạt động; mỗi quy tắc khớp ghi lại phần đóng góp.' },
  { no: '04', title: 'Chấm điểm rủi ro', body: 'Điểm so với ngưỡng đang cấu hình: dưới ngưỡng thì giao dịch được chấp thuận, từ ngưỡng trở lên thì bị gắn cờ.' },
  { no: '05', title: 'Con người xem xét', body: 'Cảnh báo vào hàng đợi. Analyst nhận cảnh báo, điều tra, chuyển cấp; Compliance Officer kết luận và đóng vụ việc.' },
];

const PROBLEMS = [
  ['gauge', 'Điểm rủi ro không giải thích được', 'Một con số đứng một mình không cho biết quy tắc nào đã khớp, tham số phiên bản nào, và dữ kiện quan sát được là gì.'],
  ['layers', 'Bối cảnh nằm rải rác', 'Giao dịch, khách hàng, thiết bị, lịch sử vụ việc nằm ở các hệ thống khác nhau; Analyst mất thời gian ghép lại thay vì phân tích.'],
  ['history', 'Không tái lập được kết luận', 'Khi quy tắc được nâng phiên bản, cảnh báo cũ không còn phản ánh cấu hình đã tạo ra nó — bản ghi mất giá trị trong kiểm toán.'],
];

const SOLUTIONS = [
  ['radar', 'Phát hiện', 'Bộ quy tắc TM và FRD chạy theo thời gian thực; giao dịch đạt ngưỡng thì bị gắn cờ và sinh cảnh báo để con người xem xét.'],
  ['git-commit-horizontal', 'Giải thích được', 'Mỗi điểm rủi ro đều mở được sang mức rủi ro, ngưỡng, quy tắc đã khớp, mức đóng góp, phiên bản quy tắc và bằng chứng liên quan.'],
  ['folder-open', 'Điều tra', 'Không gian điều tra giữ bằng chứng, ghi chú và hoạt động trong một trang; chuyển cấp đưa hồ sơ thẳng sang Compliance Officer.'],
  ['scroll-text', 'Truy vết', 'Mọi hành động nhạy cảm đều để lại dấu vết kiểm toán kèm lý do, thời điểm tuyệt đối và người thực hiện.'],
];

const NAV = [
  { id: 'problem', label: 'Vấn đề' },
  { id: 'solution', label: 'Giải pháp' },
  { id: 'how', label: 'Cách hoạt động' },
];

const LIME = '#B6F24A';
const LIME_DEEP = '#4E8A14';
const LIME_GRADIENT = 'linear-gradient(90deg, #D4FA8A 0%, #B6F24A 45%, #8FD93A 100%)';
// Readable on white: the deep end of the same green family.
const GREEN_TEXT_GRADIENT = 'linear-gradient(90deg, #3F7A0E 0%, #5FA619 55%, #7CC44F 100%)';
const INK = '#141516';
const TEXT = '#17212B';
const TEXT_2 = '#4F5A62';
const SERIF = "'Playfair Display', var(--font-sans), serif";

// Primary buttons on the landing use the lime accent (gradient added in index.css).
const LANDING_TOKENS = {
  '--accent': '#9BE22E',
  '--accent-hover': '#B6F24A',
  '--accent-press': '#7CC44F',
  '--accent-fg': INK,
  '--focus-ring': 'rgba(155,226,46,.35)',
};

const SECTION = { padding: '104px 32px', scrollMarginTop: 84 };
const INNER = { maxWidth: 1240, margin: '0 auto' };
const H2 = { margin: 0, font: '700 clamp(30px, 3.4vw, 42px)/1.18 var(--font-sans)', letterSpacing: '-.02em', color: TEXT };
const LEAD = { margin: 0, font: '400 17px/1.7 var(--font-sans)', color: TEXT_2, textWrap: 'pretty' };

function Eyebrow({ children }) {
  return (
    <span
      style={{
        alignSelf: 'flex-start',
        display: 'inline-flex',
        alignItems: 'center',
        gap: 8,
        padding: '7px 14px',
        borderRadius: 999,
        font: '700 12px/1 var(--font-sans)',
        letterSpacing: '.08em',
        textTransform: 'uppercase',
        color: LIME_DEEP,
        background: 'rgba(155,226,46,.14)',
        border: '1px solid rgba(124,196,79,.38)',
      }}
    >
      <span className="kpi-pulse" style={{ width: 7, height: 7, background: '#7CC44F' }} />
      {children}
    </span>
  );
}

// Decorative product preview for the hero (illustration, not live data).
const BARS = [38, 52, 44, 61, 48, 70, 58, 66, 50, 74, 63, 82, 69, 92];

function HeroVisual() {
  return (
    <div className="lp-hero-visual" style={{ position: 'relative', minHeight: 440 }} aria-hidden="true">
      <div
        style={{
          position: 'absolute',
          inset: '36px 0 36px 36px',
          padding: 28,
          display: 'flex',
          flexDirection: 'column',
          gap: 22,
          borderRadius: 28,
          background: 'linear-gradient(165deg, #2A2B2E 0%, #1C1D1F 100%)',
          border: '1px solid rgba(20,21,22,.1)',
          boxShadow: '0 40px 80px -36px rgba(20,21,22,.55), inset 0 1px 0 rgba(255,255,255,.06)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span className="kpi-pulse" style={{ width: 9, height: 9, background: LIME }} />
          <span style={{ font: '600 15px/1 var(--font-sans)', color: '#F3F4F0' }}>Giao dịch theo ngày</span>
          <span style={{ marginLeft: 'auto', padding: '5px 10px', borderRadius: 999, font: '500 12px/1 var(--font-sans)', color: '#C4C6C1', background: 'rgba(255,255,255,.06)' }}>
            14 ngày
          </span>
        </div>
        <div style={{ flex: 1, display: 'flex', alignItems: 'flex-end', gap: 8, paddingTop: 12, borderBottom: '1px solid rgba(255,255,255,.08)' }}>
          {BARS.map((h, i) => {
            const last = i === BARS.length - 1;
            return (
              <span
                key={i}
                className="lp-bar"
                style={{
                  flex: 1,
                  height: `${h}%`,
                  borderRadius: '8px 8px 2px 2px',
                  background: last ? LIME : 'rgba(182,242,74,.38)',
                  boxShadow: last ? '0 0 22px rgba(182,242,74,.6)' : 'none',
                  animationDelay: `${i * 0.12}s`,
                }}
              />
            );
          })}
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {['TM · Giám sát giao dịch', 'FRD · Phát hiện gian lận'].map((t) => (
            <span key={t} style={{ padding: '8px 12px', borderRadius: 999, font: '500 13px/1 var(--font-sans)', color: '#D4FA8A', background: 'rgba(182,242,74,.10)', border: '1px solid rgba(182,242,74,.25)' }}>
              {t}
            </span>
          ))}
        </div>
      </div>

      {/* Floating risk-score card */}
      <div
        className="lp-float"
        style={{
          position: 'absolute',
          top: 0,
          right: -8,
          display: 'flex',
          alignItems: 'center',
          gap: 14,
          padding: '16px 20px',
          borderRadius: 22,
          background: '#FFFFFF',
          border: '1px solid #E5EAE1',
          boxShadow: '0 24px 48px -22px rgba(20,21,22,.45)',
        }}
      >
        <svg width="58" height="58" viewBox="0 0 58 58">
          <circle cx="29" cy="29" r="24" fill="none" stroke="#EEF1E9" strokeWidth="7" />
          <circle cx="29" cy="29" r="24" fill="none" stroke="#8FD93A" strokeWidth="7" strokeLinecap="round" pathLength="100" strokeDasharray="91 100" transform="rotate(-90 29 29)" />
          <text x="29" y="34" textAnchor="middle" fontFamily="Be Vietnam Pro, sans-serif" fontSize="16" fontWeight="700" fill={INK}>91</text>
        </svg>
        <span style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <span style={{ font: '600 14px/1 var(--font-sans)', color: '#3B4A56' }}>Điểm rủi ro</span>
          <span style={{ alignSelf: 'flex-start', padding: '4px 9px', borderRadius: 999, font: '600 12px/1 var(--font-sans)', color: '#9B2226', background: '#FBEBEB' }}>
            Nghiêm trọng
          </span>
        </span>
      </div>

      {/* Floating alert card */}
      <div
        className="lp-float"
        style={{
          position: 'absolute',
          bottom: 4,
          left: -4,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          padding: '14px 18px',
          borderRadius: 20,
          background: '#FFFFFF',
          border: '1px solid #E5EAE1',
          boxShadow: '0 24px 48px -24px rgba(20,21,22,.45)',
          animationDelay: '1.6s',
        }}
      >
        <span style={{ width: 36, height: 36, borderRadius: 12, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: '#FBEBEB', color: '#C8383C' }}>
          <Icon name="bell-ring" size={18} />
        </span>
        <span style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
          <span style={{ font: '600 14px/1 var(--font-sans)', color: TEXT }}>Cảnh báo mới</span>
          <span style={{ font: '500 12px/1 var(--font-sans)', color: LIME_DEEP }}>Giao dịch đã gắn cờ</span>
        </span>
      </div>
    </div>
  );
}

export default function LandingPage() {
  const navigate = useNavigate();
  const goLogin = () => navigate('/login');

  // Cuộn mượt tới section thay vì để HashRouter đổi route (#problem không phải một route).
  const scrollTo = (e, id) => {
    e.preventDefault();
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  const toTop = (e) => {
    e?.preventDefault();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div
      className="landing"
      style={{
        ...LANDING_TOKENS,
        fontFamily: 'var(--font-sans)',
        color: TEXT,
        background: '#FFFFFF',
        minHeight: '100vh',
      }}
    >
      {/* ── Header: solid white, large dark nav ────────────────────────────── */}
      <header
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 20,
          display: 'flex',
          alignItems: 'center',
          gap: 44,
          minHeight: 84,
          padding: '12px 40px',
          background: '#FFFFFF',
          borderBottom: '1px solid #E5EAE1',
          boxShadow: '0 6px 20px -16px rgba(20,21,22,.35)',
          flexWrap: 'wrap',
        }}
      >
        <a href="#/" onClick={toTop} aria-label="hệ thống giám sát giao dịch và phát hiện gian lận — về đầu trang" style={{ display: 'inline-flex' }}>
          <AnimatedLogo height={46} />
        </a>
        <nav className="lp-nav" style={{ display: 'flex', alignItems: 'center', gap: 32, flexWrap: 'wrap' }}>
          {NAV.map((n) => (
            <a key={n.id} href={`#${n.id}`} onClick={(e) => scrollTo(e, n.id)}>
              {n.label}
            </a>
          ))}
        </nav>
        <span style={{ flex: 1 }} />
        <Button variant="primary" size="md" icon="shield-alert" onClick={goLogin} style={{ height: 42, padding: '0 22px', fontSize: 15, fontWeight: 600 }}>
          Đăng nhập
        </Button>
      </header>

      {/* ── Hero (light) ───────────────────────────────────────────────────── */}
      <section
        style={{
          position: 'relative',
          overflow: 'hidden',
          background: 'linear-gradient(180deg, #F2F9E6 0%, #F8FBF3 55%, #FFFFFF 100%)',
        }}
      >
        <div
          aria-hidden="true"
          style={{
            position: 'absolute',
            inset: 0,
            background:
              'radial-gradient(40% 55% at 8% 15%, rgba(182,242,74,.28) 0%, transparent 70%), radial-gradient(35% 45% at 95% 90%, rgba(45,212,191,.12) 0%, transparent 70%)',
          }}
        />
        <div
          aria-hidden="true"
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage:
              'linear-gradient(rgba(20,21,22,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(20,21,22,.045) 1px,transparent 1px)',
            backgroundSize: '64px 64px',
            WebkitMaskImage: 'radial-gradient(75% 75% at 50% 35%, #000 30%, transparent 100%)',
            maskImage: 'radial-gradient(75% 75% at 50% 35%, #000 30%, transparent 100%)',
          }}
        />
        <div
          className="lp-hero-grid"
          style={{
            ...INNER,
            position: 'relative',
            display: 'grid',
            gridTemplateColumns: '1.05fr .95fr',
            gap: 64,
            alignItems: 'center',
            padding: '96px 32px 104px',
          }}
        >
          <div className="lp-rise" style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
            <Eyebrow>Giám sát giao dịch theo thời gian thực</Eyebrow>
            <h1 style={{ margin: 0, fontFamily: SERIF, fontWeight: 500, letterSpacing: '-.015em', color: INK }}>
              <span style={{ display: 'block', fontSize: 'clamp(46px, 6.2vw, 80px)', lineHeight: 1.04 }}>
                Nhìn thấy{' '}
                <span
                  style={{
                    fontStyle: 'italic',
                    whiteSpace: 'nowrap', // keep "tín hiệu" on one line
                    backgroundImage: GREEN_TEXT_GRADIENT,
                    WebkitBackgroundClip: 'text',
                    backgroundClip: 'text',
                    color: 'transparent',
                  }}
                >
                  tín hiệu
                </span>
              </span>
              <span style={{ display: 'block', fontSize: 'clamp(46px, 6.2vw, 80px)', lineHeight: 1.08 }}>
                Hiểu rõ <span style={{ fontStyle: 'italic' }}>rủi ro</span>
              </span>
            </h1>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
              <Button variant="primary" size="lg" icon="shield-alert" onClick={goLogin} style={{ height: 50, padding: '0 28px', fontSize: 17, fontWeight: 600 }}>
                Bắt đầu giám sát
              </Button>
              <a
                href="#how"
                onClick={(e) => scrollTo(e, 'how')}
                className="lp-ghost"
                style={{ display: 'inline-flex', alignItems: 'center', gap: 8, height: 50, padding: '0 22px', borderRadius: 999, font: '600 16px/1 var(--font-sans)' }}
              >
                Cách hoạt động <Icon name="arrow-down" size={16} />
              </a>
            </div>
          </div>
          <HeroVisual />
        </div>
      </section>

      {/* ── Vấn đề ─────────────────────────────────────────────────────────── */}
      <section id="problem" style={{ ...SECTION, background: '#FFFFFF' }}>
        <div className="lp-split" style={{ ...INNER, display: 'grid', gridTemplateColumns: '.9fr 1.1fr', gap: 64, alignItems: 'start' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18, position: 'sticky', top: 120 }}>
            <Eyebrow>Vấn đề</Eyebrow>
            <h2 style={H2}>Tín hiệu thì nhiều, giải thích được thì hiếm</h2>
            <p style={LEAD}>
              Đội giám sát không thiếu cảnh báo. Thứ họ thiếu là đường đi ngắn nhất từ một con số tới
              bằng chứng có thể bảo vệ được trước kiểm toán.
            </p>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {PROBLEMS.map(([icon, t, b], i) => (
              <div
                key={t}
                className="lp-lift lp-light-card"
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'auto 1fr',
                  gap: 20,
                  padding: '26px 28px',
                  background: '#FFFFFF',
                  border: '1px solid #E5EAE1',
                  borderRadius: 26,
                  boxShadow: '0 10px 30px -24px rgba(20,21,22,.35)',
                }}
              >
                <span style={{ width: 52, height: 52, borderRadius: 16, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: INK, color: LIME, boxShadow: '0 10px 22px -12px rgba(20,21,22,.8)' }}>
                  <Icon name={icon} size={24} strokeWidth={2} />
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <span style={{ font: '700 13px/1 var(--font-sans)', color: LIME_DEEP, letterSpacing: '.06em' }}>0{i + 1}</span>
                  <h3 style={{ margin: 0, font: '700 19px/1.35 var(--font-sans)', color: TEXT }}>{t}</h3>
                  <p style={{ margin: 0, font: '400 15px/1.65 var(--font-sans)', color: TEXT_2, textWrap: 'pretty' }}>{b}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Giải pháp (soft lime band) ─────────────────────────────────────── */}
      <section id="solution" style={{ ...SECTION, position: 'relative', overflow: 'hidden', background: 'linear-gradient(180deg, #F1F8E4 0%, #F7FBF0 100%)' }}>
        <div
          aria-hidden="true"
          style={{ position: 'absolute', inset: 0, background: 'radial-gradient(50% 60% at 50% 0%, rgba(182,242,74,.22) 0%, transparent 70%)' }}
        />
        <div style={{ ...INNER, position: 'relative', display: 'flex', flexDirection: 'column', gap: 48 }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16, textAlign: 'center' }}>
            <span style={{ alignSelf: 'center' }}><Eyebrow>Giải pháp</Eyebrow></span>
            <h2 style={H2}>Luồng làm việc liên tục</h2>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(250px,1fr))', gap: 20 }}>
            {SOLUTIONS.map(([icon, t, b]) => (
              <div
                key={t}
                className="lp-lift lp-light-card"
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 14,
                  padding: 28,
                  borderRadius: 26,
                  background: '#FFFFFF',
                  border: '1px solid #E2ECD6',
                  boxShadow: '0 14px 34px -26px rgba(78,138,20,.45)',
                }}
              >
                <span style={{ width: 52, height: 52, borderRadius: 16, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: LIME_GRADIENT, color: INK, boxShadow: '0 10px 22px -12px rgba(143,217,58,.9)' }}>
                  <Icon name={icon} size={24} strokeWidth={2} />
                </span>
                <h3 style={{ margin: 0, font: '700 19px/1.35 var(--font-sans)', color: TEXT }}>{t}</h3>
                <p style={{ margin: 0, font: '400 15px/1.65 var(--font-sans)', color: TEXT_2, textWrap: 'pretty' }}>{b}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Cách hoạt động (timeline) ─────────────────────────────────────── */}
      <section id="how" style={{ ...SECTION, background: '#FFFFFF' }}>
        <div style={{ ...INNER, display: 'flex', flexDirection: 'column', gap: 56 }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16, textAlign: 'center' }}>
            <span style={{ alignSelf: 'center' }}><Eyebrow>Cách hoạt động</Eyebrow></span>
            <h2 style={H2}>Từ giao dịch tới kết luận có thể kiểm toán</h2>
          </div>
          <div style={{ position: 'relative', display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))', gap: 28 }}>
            <span
              className="lp-timeline-line"
              aria-hidden="true"
              style={{
                position: 'absolute',
                top: 30,
                left: '10%',
                right: '10%',
                height: 3,
                borderRadius: 3,
                background: 'linear-gradient(90deg, rgba(155,226,46,.15), #9BE22E 50%, rgba(155,226,46,.15))',
              }}
            />
            {PIPELINE.map((step) => (
              <div key={step.no} className="lp-lift" style={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, textAlign: 'center', minWidth: 0 }}>
                <span
                  style={{
                    width: 62,
                    height: 62,
                    borderRadius: '50%',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: LIME_GRADIENT,
                    color: INK,
                    font: '800 18px/1 var(--font-sans)',
                    border: '5px solid #FFFFFF',
                    boxShadow: '0 12px 26px -10px rgba(143,217,58,.75)',
                  }}
                >
                  {step.no}
                </span>
                <h3 style={{ margin: 0, font: '700 18px/1.35 var(--font-sans)', color: TEXT }}>{step.title}</h3>
                <p style={{ margin: 0, font: '400 14.5px/1.65 var(--font-sans)', color: TEXT_2, textWrap: 'pretty' }}>{step.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA band ──────────────────────────────────────────────────────── */}
      <section style={{ padding: '0 32px 104px', background: '#FFFFFF' }}>
        <div
          style={{
            ...INNER,
            position: 'relative',
            overflow: 'hidden',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 28,
            flexWrap: 'wrap',
            padding: '52px 56px',
            borderRadius: 32,
            background: LIME_GRADIENT,
            boxShadow: '0 30px 60px -34px rgba(111,170,40,.9)',
          }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <span style={{ font: '700 12px/1 var(--font-sans)', letterSpacing: '.08em', textTransform: 'uppercase', color: 'rgba(20,21,22,.7)' }}>
              Giám sát giao dịch theo thời gian thực
            </span>
            <h2 style={{ margin: 0, fontFamily: SERIF, fontWeight: 500, fontSize: 'clamp(30px, 3.6vw, 46px)', lineHeight: 1.1, color: INK }}>
              Nhìn thấy <i>tín hiệu</i>. Hiểu rõ <i>rủi ro</i>.
            </h2>
          </div>
          <button type="button" onClick={goLogin} className="lp-dark-btn">
            Bắt đầu giám sát <Icon name="arrow-right" size={18} />
          </button>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────────── */}
      <footer className="lp-foot" style={{ background: INK, color: '#F3F4F0', padding: '72px 32px 28px' }}>
        <div className="lp-foot-grid" style={{ ...INNER, display: 'grid', gridTemplateColumns: '1.5fr 1fr 1fr 1fr', gap: 48 }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <AnimatedLogo height={42} inverse />
            <p style={{ margin: 0, maxWidth: 340, font: '400 15px/1.65 var(--font-sans)', color: '#B9BCB6' }}>
              Hệ thống giám sát giao dịch và phát hiện gian lận.
            </p>
            <p style={{ margin: 0, fontFamily: SERIF, fontStyle: 'italic', fontSize: 19, color: '#D4FA8A' }}>
              Nhìn thấy tín hiệu · Hiểu rõ rủi ro
            </p>
          </div>
          <FootCol title="Khám phá">
            {NAV.map((n) => (
              <a key={n.id} href={`#${n.id}`} onClick={(e) => scrollTo(e, n.id)}>{n.label}</a>
            ))}
          </FootCol>
          <FootCol title="Hệ thống">
            <a href="#/login">Đăng nhập</a>
            <a href="#/login" onClick={(e) => { e.preventDefault(); goLogin(); }}>Bắt đầu giám sát</a>
          </FootCol>
          <FootCol title="Vai trò">
            <span>Analyst</span>
            <span>Compliance Officer</span>
            <span>Administrator</span>
          </FootCol>
        </div>
        <div
          style={{
            ...INNER,
            marginTop: 56,
            paddingTop: 22,
            borderTop: '1px solid rgba(255,255,255,.08)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 16,
            flexWrap: 'wrap',
          }}
        >
          <span style={{ font: '400 13px/1.5 var(--font-sans)', color: '#8E918B' }}>
            © {new Date().getFullYear()} hệ thống giám sát giao dịch và phát hiện gian lận · @copyright NguyenThanhTrucHa
          </span>
          <a href="#/" onClick={toTop} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            Lên đầu trang <Icon name="arrow-up" size={15} />
          </a>
        </div>
      </footer>
    </div>
  );
}

function FootCol({ title, children }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <span style={{ font: '700 13px/1 var(--font-sans)', letterSpacing: '.08em', textTransform: 'uppercase', color: '#F3F4F0' }}>
        {title}
      </span>
      <div className="lp-foot-links" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>{children}</div>
    </div>
  );
}

