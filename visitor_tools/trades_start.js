// Unusual Options draws itself without a script. At ?new=1 stands its new page (trades.js) until it takes the place of this one.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".optiontool") || (data.alone && !new URLSearchParams(location.search).has("new"))) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch(console.error);
}
