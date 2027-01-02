// Starts the tool of the Strategies page, strategies.js. If it doesn't load, the written table on the page shows instead.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".strategytool")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch((error) => {
        console.error(error);
        parentElement.closest(".block-container")?.classList.add("older");
    });
}
