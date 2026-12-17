const select = (selector) => document.querySelector(selector);
const form = select("form");
const fields = form.elements;
let leads = [];
let filter = "All";
let eventId = crypto.randomUUID();

function theme(dark) {
    document.documentElement.classList.toggle("dark", dark);
    select("#theme").textContent = dark ? "Light mode" : "Dark mode";
    localStorage.setItem("theme", dark ? "dark" : "light");
}
theme((localStorage.getItem("theme") || "dark") === "dark");
select("#theme").onclick = () =>
    theme(!document.documentElement.classList.contains("dark"));

function updateChannel() {
    const dm = fields.source.value === "instagram";
    select("#identity").textContent = dm ? "Instagram handle" : "Full name";
    fields.name.placeholder = dm ? "@username" : "Full name";
    fields.email.required = !dm;
}

form.oninput = () => {
    eventId = crypto.randomUUID();
    updateChannel();
};

function node(tag, text = "", style = "") {
    const item = document.createElement(tag);
    item.textContent = text;
    item.className = style;
    return item;
}

function fill(source, name, email, phone, message) {
    select("output").textContent = "";
    eventId = crypto.randomUUID();
    fields.source.value = source;
    fields.name.value = name;
    fields.email.value = email;
    fields.phone.value = phone;
    fields.message.value = message;
    updateChannel();
    fields.message.focus();
}

const channelNames = { instagram: "Instagram", website: "Web" };

function card(lead, active) {
    const article = node("article");
    const row = node("div", "", "row");
    const avatar = node("b", "", "avatar");
    avatar.append(
        node("span", lead.name.replace("@", "").slice(0, 1).toUpperCase()),
    );
    const identity = node("div", "", "identity");
    const sources = new Set([
        lead.source,
        ...lead.history.map((entry) => entry.source),
    ]);
    identity.append(node("strong", lead.name));
    for (const source of sources) {
        if (channelNames[source])
            identity.append(node("span", channelNames[source], "source"));
    }
    row.append(
        avatar,
        identity,
        node(
            "span",
            lead.label + " · " + lead.points + "/10",
            "tag " + lead.label,
        ),
    );
    article.append(
        row,
        node(
            "p",
            lead.status +
                " · " +
                lead.owner +
                " · " +
                Math.round(100 * lead.confidence) +
                "% confidence",
        ),
        node("div", lead.reason),
    );
    if (lead.failed)
        article.append(node("p", lead.failed + " · Queued for review"));
    const details = node("details");
    details.open = active;
    details.append(node("summary", "Conversation & details"));
    for (const entry of lead.history) {
        details.append(
            node(
                "small",
                channelNames[entry.source || lead.source] +
                    " · " +
                    new Date(entry.time).toLocaleString(),
            ),
            node("blockquote", entry.input),
        );
        if (entry.reply)
            details.append(node("blockquote", entry.reply, "outgoing"));
    }
    for (const [key, value] of Object.entries(lead.facts)) {
        if (value != null) details.append(node("div", key + " · " + value));
    }
    const preview = node("p", lead.history.at(-1).input, "preview");
    article.append(preview, details);
    if (lead.status === "Booking") {
        const times = node("div", "", "times");
        for (const slot of lead.history.at(-1).offer || []) {
            const time = slot.slice(-5);
            const choose = node("button", time + " IST", "slot");
            choose.onclick = () => {
                article.querySelector(".continue").click();
                fields.message.value = time;
            };
            times.append(choose);
        }
        details.append(times);
    }
    if (!["Opted out", "Human review"].includes(lead.status)) {
        const reply = node("button", "Continue conversation", "continue");
        reply.onclick = () =>
            fill(
                lead.source,
                lead.name,
                lead.contacts.find(
                    (item) => item.includes("@") && !item.startsWith("@"),
                ) || "",
                lead.contacts.find((item) => /^\d+$/.test(item)) || "",
                "",
            );
        article.append(reply);
    }
    return article;
}

function matches(lead, label) {
    if (label === "Review") return lead.status === "Human review";
    return label === "All" || lead.label === label;
}

function render(activeId) {
    const stats = select("#stats");
    const inbox = select("#inbox");
    inbox.replaceChildren();
    stats.replaceChildren();
    for (const label of ["All", "Hot", "Warm", "Cold", "Review"]) {
        const count = leads.filter((item) => matches(item, label)).length;
        const button = node("button");
        button.setAttribute("aria-pressed", label === filter);
        const ring = node("b");
        ring.append(node("span", count));
        button.append(ring, label);
        button.onclick = () => {
            filter = label;
            render();
        };
        stats.append(button);
    }
    for (const lead of leads) {
        if (matches(lead, filter))
            inbox.append(card(lead, lead.id === activeId));
    }
    if (!inbox.children.length) {
        const empty = node("article", "", "empty");
        empty.append(
            node(
                "h2",
                leads.length
                    ? "No " + filter.toLowerCase() + " leads yet"
                    : "Try a sample enquiry",
            ),
            node(
                "p",
                "I own a clinic and need a website in 3 weeks. Budget INR 80000.",
            ),
        );
        const sample = node("button", "Fill sample DM");
        sample.onclick = () =>
            fill(
                "instagram",
                "@demo_clinic",
                "clinic@example.com",
                "",
                "I own a clinic and need a website in 3 weeks. Budget INR 80000.",
            );
        empty.append(sample);
        inbox.append(empty);
    }
}

async function refresh(id) {
    const data = await (await fetch("/leads")).json();
    leads = data.leads.sort((a, b) => b.updated.localeCompare(a.updated));
    render(id);
}

form.onsubmit = async (event) => {
    event.preventDefault();
    const output = select("output");
    const button = select(".primary");
    const data = Object.fromEntries(new FormData(form));
    const payload =
        data.source === "instagram"
            ? {
                  source: data.source,
                  event_id: eventId,
                  sender: data.name,
                  text: data.message,
                  email: data.email,
                  phone: data.phone,
              }
            : { ...data, submission_id: eventId };
    button.disabled = true;
    form.inert = true;
    output.textContent = "Qualifying with Groq…";
    try {
        const response = await fetch("/leads", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok)
            throw Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "Check your enquiry details",
            );
        filter = "All";
        await refresh(result.id);
        form.reset();
        updateChannel();
        eventId = crypto.randomUUID();
        output.textContent = result.label + " · " + result.status;
        if (matchMedia("(max-width: 800px)").matches)
            select("#inbox article").scrollIntoView({ block: "start" });
    } catch (error) {
        output.textContent = error.message;
    } finally {
        button.disabled = false;
        form.inert = false;
    }
};
refresh().catch(
    () => (select("output").textContent = "Could not load the inbox."),
);
