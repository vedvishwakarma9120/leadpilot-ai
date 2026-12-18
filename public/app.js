const select = (selector) => document.querySelector(selector);
const form = select("form");
const fields = form.elements;
let leads = [];
let filter = "All";
let eventId = crypto.randomUUID();
let replyTo = null;

function setReplyTarget(id) {
    replyTo = id;
    select("aside h2").textContent = id ? "Customer reply" : "New enquiry";
    select("#cancelReply").hidden = !id;
}

select("#cancelReply").onclick = () => {
    form.reset();
    setReplyTarget(null);
    updateChannel();
    eventId = crypto.randomUUID();
};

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
    fields.email.closest("label").hidden = dm;
    fields.email.disabled = dm;
    fields.email.required = !dm;
}

updateChannel();

form.oninput = (event) => {
    if (event.target !== fields.message) setReplyTarget(null);
    eventId = crypto.randomUUID();
    updateChannel();
};

function node(tag, text = "", style = "") {
    const item = document.createElement(tag);
    item.textContent = text;
    item.className = style;
    return item;
}

function fill(source, name, email, phone, message, id = null) {
    setReplyTarget(id);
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

function showDeals(open) {
    select("main").hidden = open;
    select("#deals").hidden = !open;
    select("#inboxTab").setAttribute("aria-pressed", !open);
    select("#dealsTab").setAttribute("aria-pressed", open);
}
select("#rulesButton").onclick = () => select("#rules").showModal();
select("#closeRules").onclick = () => select("#rules").close();
select("#inboxTab").onclick = () => showDeals(false);
select("#dealsTab").onclick = () => showDeals(true);
select("#cancel").onclick = () => select("#decision").close();

async function changeLead(lead, action) {
    const path = "/leads/" + lead.id;
    const response = action
        ? await fetch(path + "/actions", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(action),
          })
        : await fetch(path, { method: "DELETE" });
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw Error(
            typeof error.detail === "string"
                ? error.detail
                : "Unable to update lead. Try again.",
        );
    }
    await refresh(action?.message ? lead.id : undefined);
}

function decide(lead, deleting) {
    const dialog = select("#decision");
    select("#decisionTitle").textContent =
        (deleting ? "Delete " : "Close ") + lead.name + "?";
    select("#explanation").textContent = deleting
        ? "This permanently removes the lead, messages, reservation and deal record. You cannot undo this."
        : "Choose the outcome. The conversation will move to Deals.";
    const options = select("#options");
    options.replaceChildren();
    for (const label of deleting
        ? ["Delete permanently"]
        : ["Successful", "Unsuccessful"]) {
        const button = node("button", label, deleting ? "danger" : "");
        button.onclick = async () => {
            dialog.inert = true;
            try {
                await changeLead(
                    lead,
                    deleting
                        ? null
                        : { outcome: label, action_id: crypto.randomUUID() },
                );
                dialog.close();
                select("output").textContent = deleting
                    ? "Lead deleted"
                    : label + " deal saved";
            } catch (error) {
                select("#explanation").textContent = error.message;
            } finally {
                dialog.inert = false;
            }
        };
        options.append(button);
    }
    dialog.showModal();
    select("#cancel").focus();
}

function bubble(text, style) {
    const box = node("blockquote", "", style);
    // Link only web URLs. Everything else stays plain text.
    for (const part of text.split(/(https?:\/\/[^\s<>]+)/gi)) {
        if (/^https?:\/\//i.test(part) && URL.canParse(part)) {
            const link = node("a", part);
            link.href = part;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            box.append(link);
        } else box.append(part);
    }
    return box;
}

function conversation(lead) {
    const chat = node("div", "", "chat");
    for (const entry of lead.history) {
        const stamp = new Date(entry.time).toLocaleString();
        const channel = channelNames[entry.source || lead.source];
        if (entry.outcome) {
            chat.append(node("small", entry.outcome + " deal · " + stamp));
        } else if (entry.actor === "Sales") {
            chat.append(
                node("small", "Sales · " + channel + " · " + stamp, "right"),
                bubble(entry.message, "outgoing sales"),
            );
        } else {
            chat.append(
                node("small", channel + " · " + stamp),
                bubble(entry.input, "incoming"),
            );
            if (entry.reply)
                chat.append(
                    node("small", "LeadPilot · Automated", "right"),
                    bubble(entry.reply, "outgoing"),
                );
        }
    }
    return chat;
}

function composer(lead) {
    const reply = node("form", "", "composer");
    const input = node("textarea");
    input.rows = 2;
    input.maxLength = 3000;
    input.required = true;
    input.placeholder = "Reply as Sales or paste a link…";
    input.setAttribute("aria-label", "Sales reply");
    const send = node("button", "Send", "primary");
    const hint = node(
        "small",
        "Simulated reply via " +
            channelNames[lead.history.at(-1).source] +
            " · Sales takes over after sending",
    );
    reply.append(input, send, hint);
    let actionId = crypto.randomUUID();
    input.oninput = () => (actionId = crypto.randomUUID());
    reply.onsubmit = async (event) => {
        event.preventDefault();
        if (!input.value.trim()) return;
        reply.inert = true;
        try {
            await changeLead(lead, {
                message: input.value.trim(),
                action_id: actionId,
            });
        } catch (error) {
            hint.textContent = error.message;
        } finally {
            reply.inert = false;
        }
    };
    return reply;
}

function renderDeals() {
    const tables = select("#tables");
    tables.replaceChildren();
    for (const outcome of ["Successful", "Unsuccessful"]) {
        const records = leads.filter((lead) => lead.outcome === outcome);
        const panel = node("article");
        panel.append(node("h2", outcome + " deals · " + records.length));
        const table = node("table");
        const header = table.createTHead().insertRow();
        for (const title of ["Lead", "Source", "Score", "Closed", "Actions"])
            header.append(node("th", title));
        const body = table.createTBody();
        for (const lead of records) {
            const row = body.insertRow();
            const channels = new Set(
                lead.history.map((entry) => channelNames[entry.source]),
            );
            for (const text of [
                lead.name,
                [...channels].join(", "),
                lead.label,
                new Date(lead.closed_at).toLocaleString(),
            ])
                row.insertCell().textContent = text;
            const view = node("button", "View chat");
            const remove = node("button", "Delete", "danger");
            remove.onclick = () => decide(lead, true);
            row.insertCell().append(view, remove);
            const log = body.insertRow();
            log.hidden = true;
            const cell = log.insertCell();
            cell.colSpan = 5;
            view.onclick = () => {
                log.hidden = !log.hidden;
                view.textContent = log.hidden ? "View chat" : "Hide chat";
                if (!log.hidden) cell.replaceChildren(conversation(lead));
            };
        }
        const scroll = node("div", "", "tableScroll");
        scroll.append(table);
        panel.append(scroll);
        if (!records.length)
            panel.append(
                node("p", "No " + outcome.toLowerCase() + " deals yet"),
            );
        tables.append(panel);
    }
}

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
    const reviewing = lead.status === "Human review";
    row.append(
        avatar,
        identity,
        node(
            "span",
            reviewing ? "Review" : lead.label + " · " + lead.points + "/10",
            reviewing ? "tag Review" : "tag " + lead.label,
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
    const chat = conversation(lead);
    details.append(node("summary", "Conversation & details"), chat);
    details.ontoggle = () => {
        if (details.open) chat.scrollTop = chat.scrollHeight;
    };
    if (lead.status !== "Opted out") details.append(composer(lead));
    else details.append(node("p", "Customer opted out. Replies are disabled."));
    for (const [key, value] of Object.entries(lead.facts)) {
        if (value != null) details.append(node("div", key + " · " + value));
    }
    const last = lead.history.at(-1);
    const preview = node("p", last.message || last.input, "preview");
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
    const actions = node("footer");
    const close = node("button", "Close lead");
    close.onclick = () => decide(lead, false);
    const remove = node("button", "Delete", "danger");
    remove.onclick = () => decide(lead, true);
    actions.append(close, remove);
    details.append(actions);
    if (lead.status !== "Opted out") {
        const reply = node("button", "Simulate customer reply", "continue");
        reply.onclick = () =>
            fill(
                lead.source,
                lead.name,
                lead.contacts.find(
                    (item) => item.includes("@") && !item.startsWith("@"),
                ) || "",
                lead.contacts.find((item) => /^\d+$/.test(item)) || "",
                "",
                lead.id,
            );
        details.append(reply);
    }
    return article;
}

function matches(lead, label) {
    if (lead.outcome) return false;
    if (lead.status === "Human review") return label === "All" || label === "Review";
    return label === "All" || lead.label === label;
}

function render(activeId) {
    renderDeals();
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
    const button = form.querySelector(".primary");
    const data = Object.fromEntries(new FormData(form));
    const payload =
        data.source === "instagram"
            ? {
                  source: data.source,
                  event_id: eventId,
                  sender: data.name,
                  text: data.message,
                  phone: data.phone,
              }
            : { ...data, submission_id: eventId };
    if (replyTo) payload.reply_to = replyTo;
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
        setReplyTarget(null);
        updateChannel();
        eventId = crypto.randomUUID();
        output.textContent = result.status === "Human review"
            ? "Human review · Assigned to Sales"
            : result.label + " · " + result.status;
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
