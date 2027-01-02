// Starts Risk Monitor, risks.js. If it doesn't load, the written signs on the page show instead.
export default function ({ data, parentElement }) {
    if (parentElement.querySelector(".risktool")) return;
    import(data.next).then(({ default: run }) => run({ data, parentElement })).catch((error) => {
        console.error(error);
        parentElement.closest(".block-container")?.classList.add("older");
    });
}
