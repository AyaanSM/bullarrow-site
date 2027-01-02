// Is This Growth Realistic? draws itself without a script. At ?new=1 stands its new page (realistic.js) until it takes the place of this one.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".growtool") || !new URLSearchParams(location.search).has("new")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch(console.error);
}
