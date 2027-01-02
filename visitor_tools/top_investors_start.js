// Starts the tool of Top Investors, top_investors.js. If it doesn't load, the written page on the page shows instead.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".investortool")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch((error) => {
        console.error(error);
        parentElement.closest(".block-container")?.classList.add("older");
    });
}
