// Starts the tool of Is This Growth Realistic?, realistic.js. If it doesn't load, the written answer on the page shows instead.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".growtool")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch((error) => {
        console.error(error);
        parentElement.closest(".block-container")?.classList.add("older");
    });
}
