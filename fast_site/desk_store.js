// What the site's admins decided about posts on social networks, and the numbers they typed in. Nothing in here is about a visitor.
// The posts themselves are in the private storage, see desk.js, which is the only one that asks this. One store holds it all.

import { DurableObject } from "cloudflare:workers";

const FIRST = [{ id: "instagram", name: "Instagram" }, { id: "x", name: "X" }];

export class Desk extends DurableObject {
    constructor(state, env) {
        super(state, env);
        state.storage.sql.exec("CREATE TABLE IF NOT EXISTS posts (slug TEXT PRIMARY KEY, about TEXT)");
        state.storage.sql.exec("CREATE TABLE IF NOT EXISTS numbers (slug TEXT, network TEXT, about TEXT, PRIMARY KEY (slug, network))");
    }

    networks() { return this.ctx.storage.kv.get("networks") ?? FIRST; }

    /** {posts: {slug: what was decided}, numbers: {slug: {network: {views, likes, comments, shares, at}}}, networks} */
    all() {
        const { sql } = this.ctx.storage, numbers = {};
        for (const { slug, network, about } of sql.exec("SELECT * FROM numbers")) (numbers[slug] ??= {})[network] = JSON.parse(about);
        return { posts: Object.fromEntries(sql.exec("SELECT * FROM posts").toArray().map(({ slug, about }) => [slug, JSON.parse(about)])), numbers, networks: this.networks() };
    }

    /** Joins this with what was decided before. */
    decide(slug, about) {
        const before = this.ctx.storage.sql.exec("SELECT about FROM posts WHERE slug = ?", slug).toArray()[0];
        this.ctx.storage.sql.exec("INSERT OR REPLACE INTO posts VALUES (?, ?)", slug, JSON.stringify({ ...JSON.parse(before?.about ?? "{}"), ...about }));
    }

    count(slug, network, about) { this.ctx.storage.sql.exec("INSERT OR REPLACE INTO numbers VALUES (?, ?, ?)", slug, network, JSON.stringify(about)); }

    remove(slug) {
        this.ctx.storage.sql.exec("DELETE FROM posts WHERE slug = ?", slug);
        this.ctx.storage.sql.exec("DELETE FROM numbers WHERE slug = ?", slug);
    }

    /** false if there is one with this name already, or too many. */
    add(id, name) {
        const now = this.networks();
        if (now.length >= 12 || now.some((one) => one.id === id)) return false;
        this.ctx.storage.kv.put("networks", [...now, { id, name }]);
        return true;
    }
}
