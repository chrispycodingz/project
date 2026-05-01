# MARKETGRADE
#### Video Demo: https://youtu.be/8uslOK6L5Q8
## Description
**Marketgrade** is a high-performance web application designed to evaluate and track the value of Pokémon trading cards. By leveraging the Pokémon TCG SDK, the application provides users with instant access to raw market values and projected PSA graded valuations (Grades 1–10). 
The project was born out of a realization that most hobbyist web applications neglect the principle of simplicity and data integrity. **Marketgrade** focuses on a curated feature set and a robust mathematical model to provide a streamlined appraisal tool for collectors.
---
## Key Features
### 1. Dynamic Search with Real-Time Feedback
The landing page features a robust search interface with built-in search tips for advanced API querying. To enhance UX, a JavaScript-driven loading state informs users of active data retrieval, preventing "dead-clicks" during high-volume queries.
### 2. Dual-Layer Valuation Engine
To provide realistic graded projections, Marketgrade utilizes a two-stage economic model:
* **Logarithmic Scarcity Scaling:** The PSA 10 "Ceiling" is determined by a logarithmic scale based on the PSA Population Report. This ensures "Low Pop" cards receive a higher value premium, mimicking real-world market behavior.
* **Strict Hierarchical Waterfall:** To prevent "price flipping" (where a lower grade accidentally outvalues a higher one), I implemented a **Waterfall Decay Algorithm**. This ensures that every grade is anchored to the tier above it, guaranteeing a logical and consistent price decrease from Mint to Poor condition.
### 3. Full 1–10 Grading Matrix
Users can "drill down" into any specific card to see a comprehensive valuation table. This table projects values for every grade from PSA 10 (Gem Mint) down to PSA 1 (Poor), alongside the raw ungraded market value.
### 4. Performance-Optimized "Digital Binder"
Speed was a primary concern during development. To prevent API latency from affecting the user's collection, Marketgrade implements **Server-Side Data Persistence**: 
* **One-Time Calculation:** Graded values are calculated and stored in the SQLite database at the moment of saving.
* **Instant Retrieval:** The Binder loads directly from local storage, eliminating the need for external API calls during routine browsing.
---
## Performance & Reliability Engineering
### 1. Database Indexing (B-Tree Optimization)
To ensure the "Digital Binder" scales effectively, I implemented **B-Tree Indexing** on the `user_id` column of the `collection` table. This reduced the time complexity of collection lookups from $O(N)$ to $O(\log N)$, ensuring near-instant page loads even for high-volume users.
### 2. Defensive Programming & Data Sanitization
The application implements strict **Input Sanitization** for API and database interactions. By utilizing `try/except` blocks and `NoneType` handling during type casting (e.g., converting Population Reports from empty strings to integers), the app prevents runtime `ValueErrors` caused by inconsistent external data.
### 3. Concurrency and WAL Mode
The database is configured with **Write-Ahead Logging (WAL)**. This allows the application to handle multiple simultaneous read requests (browsing the binder) while a write request (saving a card) is in progress, significantly improving responsiveness and preventing database locks.
---
## Technical Architecture
### Tech Stack
* **Backend:** Python / Flask
* **Database:** SQLite3 (relational storage with B-Tree Indexing)
* **Frontend:** HTML5, CSS3 (Bootstrap 5), and JavaScript
* **API:** Pokémon TCG SDK v2
### File Structure
* **`app.py`**: The central controller. Manages user authentication, search routing, and the data-handling logic for the collection.
* **`helpers.py`**: The engine of the app. Contains the `search` and `lookup` functions for API interaction and the core valuation logic, including the Logarithmic Scarcity Scaling and Waterfall Decay Algorithm. By separating business logic from routing, the codebase remains modular and maintainable.
* **`templates/`**: Jinja2 HTML templates for all views, including the landing search page, card detail drill-down, and the Digital Binder collection interface.
* **`static/`**: CSS stylesheets and JavaScript files responsible for the loading state UX and client-side interactivity.
* **`marketgrade.db`**: The SQLite database storing user accounts and saved collection data, configured with WAL mode and B-Tree indexing for optimal read/write performance.
---
## Design Decisions
One of the most deliberate choices in this project was rejecting feature bloat in favour of precision. Many card valuation tools attempt to do too much — price history graphs, bulk imports, social features — and end up doing none of it well. Marketgrade is intentionally narrow in scope: find a card, understand its value across every grade, save it. That constraint forced cleaner code and a better user experience.

The decision to store calculated graded values at save-time rather than re-computing them on each binder load was similarly intentional. It trades a small amount of storage for a significant gain in perceived performance — a worthwhile exchange for a collection tool that users return to repeatedly.
