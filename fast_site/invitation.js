// The invitation to create an account, which worker.js sends in place of a page that needs one. The address stays that page's own.

const { root } = window.offherdSite;

const used = document.cookie.match(/offherd_way=(\w+)/)?.[1]; // as in account.js
if (used) document.querySelector(`[data-id="way_${used}"]`)?.setAttribute("data-used", "");

document.querySelector("#page").addEventListener("click", ({ target }) => {
    const id = target.closest("[data-id]")?.dataset.id;
    if (id?.startsWith("way_")) location.href = `${root}/sign-in/${id.slice(4)}?back=${encodeURIComponent(location.pathname + location.search + location.hash)}`;
});

// Signed in since, in another tab. worker.js took this cookie away with the invitation, so this can't go round in circles
const look = () => { if (!document.hidden && document.cookie.includes("offherd_signed_in=1")) location.reload(); };
document.addEventListener("visibilitychange", look);
addEventListener("pageshow", look);
