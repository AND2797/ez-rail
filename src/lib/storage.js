const LAST_SEARCH_KEY = "railboard:last-search";

export function saveRecentSearch(payload) {
  localStorage.setItem(LAST_SEARCH_KEY, JSON.stringify(payload));
}

export function loadRecentSearch() {
  try {
    return JSON.parse(localStorage.getItem(LAST_SEARCH_KEY));
  } catch {
    return null;
  }
}
