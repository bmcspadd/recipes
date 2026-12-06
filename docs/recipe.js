// Tap a step to mark it done.
document.querySelectorAll('.steps li').forEach(function (li) {
  li.addEventListener('click', function () { li.classList.toggle('done'); });
});
// Keep the screen on while a recipe is open, where the browser allows it.
(function () {
  if (!('wakeLock' in navigator)) return;
  function lock() { navigator.wakeLock.request('screen').catch(function () {}); }
  lock();
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') lock();
  });
})();
