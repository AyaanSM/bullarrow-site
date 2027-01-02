// Starts Unusual Options, trades.js. If it doesn't load, the list on the page shows instead.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".optiontool")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch((error) => {
        console.error(error);
        parentElement.closest(".block-container")?.classList.add("older");
    });
}
