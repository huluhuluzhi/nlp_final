/* Shared interaction controller for every renderer. */
function initInfographicAnimation(animationConfig, autoplayInterval) {
  const stages = Array.isArray(animationConfig?.stages) ? animationConfig.stages : [];
  const body = document.body, explanation = document.getElementById('explanation');
  const progress = document.getElementById('progress'), nextBtn = document.getElementById('nextBtn');
  const autoBtn = document.getElementById('autoBtn'), demoBtn = document.getElementById('demoBtn');
  let currentStage = 0, autoTimer = null;
  const updateProgress = () => { progress.textContent = `${currentStage} / ${stages.length}`; nextBtn.disabled = !stages.length || currentStage >= stages.length; };
  function stopAutoplay(){ if(autoTimer) clearInterval(autoTimer); autoTimer=null; autoBtn.textContent='自动播放'; }
  function showStaticDiagram(){ stopAutoplay(); body.classList.add('static-full'); body.classList.remove('demo-mode'); currentStage=stages.length; document.querySelectorAll('.anim-target').forEach(el=>el.classList.add('revealed')); document.querySelectorAll('[data-final-width]').forEach(el=>el.setAttribute('width',el.dataset.finalWidth)); explanation.textContent='完整静态信息图；点击“播放演示”可按步骤讲解。'; updateProgress(); }
  function resetDemo(){ stopAutoplay(); body.classList.remove('static-full'); body.classList.add('demo-mode'); currentStage=0; document.querySelectorAll('.anim-target').forEach(el=>el.classList.remove('revealed','current-focus')); document.querySelectorAll('[data-final-width]').forEach(el=>el.setAttribute('width','0')); explanation.textContent=stages.length?'点击“下一步”开始讲解。':'当前图表没有动画步骤。'; updateProgress(); }
  function revealNext(){ if(currentStage>=stages.length){stopAutoplay();return} document.querySelectorAll('.current-focus').forEach(el=>el.classList.remove('current-focus')); const step=stages[currentStage],target=document.getElementById(step.target_id); if(target){target.style.transitionDuration=`${step.duration||.6}s`;target.classList.add('revealed','current-focus');target.querySelectorAll('[data-final-width]').forEach(el=>el.setAttribute('width',el.dataset.finalWidth))} currentStage++;explanation.textContent=step.explanation||`阶段 ${currentStage}`;updateProgress();if(currentStage>=stages.length)stopAutoplay(); }
  function toggleAutoplay(){ if(autoTimer){stopAutoplay();return} if(!body.classList.contains('demo-mode')||currentStage>=stages.length)resetDemo();if(!stages.length)return;autoBtn.textContent='暂停播放';revealNext();autoTimer=setInterval(revealNext,autoplayInterval); }
  demoBtn?.addEventListener('click',resetDemo);nextBtn?.addEventListener('click',revealNext);autoBtn?.addEventListener('click',toggleAutoplay);document.getElementById('resetBtn')?.addEventListener('click',showStaticDiagram);
  const tooltip=document.getElementById('tooltip');document.querySelectorAll('[data-tooltip]').forEach(el=>{el.addEventListener('mouseenter',()=>{tooltip.textContent=el.dataset.tooltip||'';tooltip.style.opacity='1'});el.addEventListener('mousemove',event=>{tooltip.style.left=`${event.clientX}px`;tooltip.style.top=`${event.clientY}px`});el.addEventListener('mouseleave',()=>tooltip.style.opacity='0')});
  showStaticDiagram(); const screenshotState=new URLSearchParams(location.search).get('screenshot'); if(screenshotState){body.classList.add('screenshot-mode');if(screenshotState==='initial')resetDemo();else showStaticDiagram()}
  window.infographicAnimation={showStaticDiagram,resetDemo,revealNext,stopAutoplay};
}
