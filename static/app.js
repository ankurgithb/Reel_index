// The token stays in this tab's memory: refresh the page and it is gone.
let token = "";
const $ = (id) => document.getElementById(id);
const say = (message) => { $("status").textContent = message; };

async function call(path, options) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed.");
  return data;
}

$("index").addEventListener("click", async () => {
  const file = $("file").files[0];
  if (!file) return say("Choose a JSON file first.");
  $("index").disabled = true;
  $("results").replaceChildren();
  say("Indexing your reels...");
  try {
    const data = await call("/api/upload", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: file,
    });
    token = data.token;
    say(`Indexed ${data.count} reels. Search below.`);
    $("import").open = false;
  } catch (error) {
    say(error.message);
  } finally {
    $("index").disabled = false;
  }
});

$("cutoff").addEventListener("input", () => {
  $("cutoff-value").textContent = Number($("cutoff").value).toFixed(2);
});

$("search").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!token) return say("Index your JSON file first.");
  try {
    const data = await call("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Session-Token": token },
      body: JSON.stringify({ query: $("query").value, min_score: Number($("cutoff").value) }),
    });
    say(data.results.length ? `${data.results.length} results` : "No results. Try lowering the similarity limit.");
    $("results").replaceChildren(...data.results.map(card));
  } catch (error) {
    say(error.message);
  }
});

// textContent only: captions are never treated as HTML.
function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function card(reel) {
  const who = reel.username ? `@${reel.username}` : reel.name || "Unknown account";
  const match = reel.exact ? "Exact match" : "Similar";
  const link = element("a", "Open reel ↗", "open");
  link.href = reel.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";

  const item = document.createElement("li");
  item.append(
    element("strong", who),
    element("span", `${match} · cosine ${reel.score.toFixed(2)}`, "muted"),
    element("p", reel.caption),
    link,
  );
  return item;
}