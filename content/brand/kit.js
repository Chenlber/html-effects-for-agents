/* 栖物 QIWU · demo 运行时：统一处理「卡片 iframe 自动往返」与「全屏真实滚动」双模式。
   卡片内：p 为 0→1→0 的三角波；全屏：p 为真实滚动进度（可用 opts.progress 覆写）。
   父页通过 postMessage('demo:play' / 'demo:pause') 控制离屏暂停。 */
window.DemoKit = (function () {
  'use strict';
  var state = { mini: true, paused: false, reduced: false };

  function scrollProgress() {
    var se = document.scrollingElement || document.documentElement;
    var y = window.scrollY || se.scrollTop || document.body.scrollTop || 0;
    var max = Math.max(1, (se.scrollHeight || document.documentElement.scrollHeight) - window.innerHeight);
    return Math.min(1, Math.max(0, y / max));
  }

  function start(opts) {
    opts = opts || {};
    var root = document.documentElement;
    var forceFull = /[?&]full=1/.test(window.location.search);
    var mini = forceFull ? false : (function () {
      try { return window.self !== window.top; } catch (e) { return true; }
    })();
    state.mini = mini;
    state.reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    root.classList.add(mini ? 'is-mini' : 'is-full');

    window.addEventListener('message', function (e) {
      if (!e) return;
      if (e.data === 'demo:pause') { state.paused = true; root.classList.add('is-paused'); }
      else if (e.data === 'demo:play') { state.paused = false; root.classList.remove('is-paused'); }
    });

    var dur = opts.miniDuration || 5600;
    var last = 0;
    function frame(now) {
      if (now - last >= 30) {
        last = now;
        var p;
        if (mini) {
          if (state.reduced) p = (opts.reducedFrame == null) ? 0.72 : opts.reducedFrame;
          else { var t = (now % dur) / dur; p = t < 0.5 ? t * 2 : 2 - t * 2; }
        } else {
          p = opts.progress ? opts.progress() : scrollProgress();
        }
        if (!state.paused && opts.onFrame) {
          opts.onFrame(p, { mini: mini, full: !mini, reduced: state.reduced, now: now });
        }
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
    return state;
  }

  return { start: start, scrollProgress: scrollProgress, state: state };
})();
