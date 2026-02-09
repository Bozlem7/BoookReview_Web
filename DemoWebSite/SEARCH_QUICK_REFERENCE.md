# Search Function Redesign - Quick Reference

## Current Filtering Implementation

### Where Search Filters Are Applied

**File**: [website/views.py](website/views.py#L477-L560) - `search()` function

### Current Filtering Logic

```python
search_term = f"%{query}%"

# SQL Query (lines ~510-523)
cursor.execute(
    """
    SELECT
        b.BookID,
        b.BookName AS BookTitle,
        a.AuthorFirstName,
        a.AuthorLastName,
        b.BookImagePath,
        ab.AverageScore,
        ab.CommentCount
    FROM dbo.Book b
    INNER JOIN dbo.Author a ON b.AuthorID = a.AuthorID
    INNER JOIN dbo.vw_AllBooks ab ON b.BookID = ab.BookID
    WHERE b.BookName LIKE ? 
       OR a.AuthorFirstName LIKE ? 
       OR a.AuthorLastName LIKE ?
    ORDER BY b.BookName ASC
    """,
    (search_term, search_term, search_term)
)
```

---

## Filtering Criteria - What is Searched?

### 1️⃣ Book Title (Partial Match)
```sql
WHERE b.BookName LIKE ?
```
- **Table**: `dbo.Book`
- **Column**: `BookName`
- **Match Type**: Partial (case-insensitive)
- **Example**: "Harry" matches "Harry Potter", "Harry Potter's London", etc.

### 2️⃣ Author First Name (Partial Match)
```sql
OR a.AuthorFirstName LIKE ?
```
- **Table**: `dbo.Author`
- **Column**: `AuthorFirstName`
- **Match Type**: Partial (case-insensitive)
- **Example**: "J" matches "J.K.", "Jane", "John", etc.

### 3️⃣ Author Last Name (Partial Match)
```sql
OR a.AuthorLastName LIKE ?
```
- **Table**: `dbo.Author`
- **Column**: `AuthorLastName`
- **Match Type**: Partial (case-insensitive)
- **Example**: "Row" matches "Rowling", "Rowley", etc.

---

## SQL Query Breakdown

### Database JOINs
```
dbo.Book (b)
    │
    ├─→ INNER JOIN dbo.Author (a)
    │   ON b.AuthorID = a.AuthorID
    │
    └─→ INNER JOIN dbo.vw_AllBooks (ab)
        ON b.BookID = ab.BookID
```

### Selected Columns & Their Purpose

| Column | Source Table | Purpose | Used For |
|--------|--------------|---------|----------|
| `BookID` | `dbo.Book` | Unique identifier | Navigation link |
| `BookName` | `dbo.Book` | Book title | Display in results |
| `AuthorFirstName` | `dbo.Author` | Author's first name | Display full author |
| `AuthorLastName` | `dbo.Author` | Author's last name | Display full author |
| `BookImagePath` | `dbo.Book` | Path to cover image | Display book cover |
| `AverageScore` | `dbo.vw_AllBooks` | Average rating | Show ★ rating |
| `CommentCount` | `dbo.vw_AllBooks` | Number of reviews | Show review count |

---

## Frontend Display

**File**: [website/templates/search_results.html](website/templates/search_results.html)

### What is Displayed for Each Result

```html
┌─────────────────────────────────────┐
│     📖 BOOK COVER IMAGE             │ ← BookImagePath
├─────────────────────────────────────┤
│ Book Title                          │ ← BookTitle (BookName)
├─────────────────────────────────────┤
│ Author Name                         │ ← AuthorFirstName + AuthorLastName
├─────────────────────────────────────┤
│ ★ 4.5          │ 42 yorum          │ ← AverageScore, CommentCount
└─────────────────────────────────────┘
   (Entire card is clickable)
        ↓ (Link to)
   /book/{BookID}
```

### Code for Combined Author Display
```python
# Backend (views.py, lines ~525-527)
author_first = getattr(r, 'AuthorFirstName', None) or ''
author_last = getattr(r, 'AuthorLastName', None) or ''
author_full = ' '.join(filter(None, [author_first.strip(), author_last.strip()]))

# Template (search_results.html)
{% if book.AuthorFullName %}
<p class="book-author">{{ book.AuthorFullName }}</p>
{% else %}
<p class="book-author">Bilinmiyor</p>
{% endif %}
```

---

## Examples of Search Behavior

### Example 1: Search "Stephen King"
**Input**: "Stephen King"  
**Matches**:
- ✅ Books with title containing "Stephen King" → `b.BookName LIKE '%Stephen King%'`
- ✅ Authors with first name "Stephen" → `a.AuthorFirstName LIKE '%Stephen King%'`
- ✅ Authors with last name "King" → `a.AuthorLastName LIKE '%Stephen King%'`

**Result**: All Stephen King books + any other book with "King" in title or author name

---

### Example 2: Search "John"
**Input**: "John"  
**Matches**:
- ✅ Books with "John" in title (e.g., "John Carter") → `b.BookName LIKE '%John%'`
- ✅ Authors with "John" as first name (e.g., John Grisham) → `a.AuthorFirstName LIKE '%John%'`
- ✅ Authors with "John" as last name → `a.AuthorLastName LIKE '%John%'`

**Result**: Multiple potential matches from different categories

---

### Example 3: Search "Tolkien"
**Input**: "Tolkien"  
**Matches**:
- ✅ Books with "Tolkien" in title → `b.BookName LIKE '%Tolkien%'`
- ✅ Authors with "Tolkien" in first name → `a.AuthorFirstName LIKE '%Tolkien%'`
- ✅ Authors with "Tolkien" in last name → `a.AuthorLastName LIKE '%Tolkien%'`

**Result**: All J.R.R. Tolkien books (surname matches), plus any other books mentioning "Tolkien"

---

## Image Handling

### Supported Image Path Formats

✅ **Database Path**: `/uploads/books/harry_potter.jpg`  
✅ **HTTP URL**: `https://cdn.example.com/covers/book.jpg`  
✅ **Relative Static**: `/static/images/books/book.jpg`  
✅ **Filename Only**: `book.jpg` (auto-prefixed to `/static/images/books/`)  

### Processing Flow
```
Database (BookImagePath)
    ↓ (Backend: views.py, lines ~521-523)
Extract filename + validate path
    ↓
Add `/static/images/books/` prefix if needed
    ↓ (Frontend: search_results.html)
Check if starts with http/https or /static/
    ↓
If missing image → Show book icon placeholder
    ↓
Display in template with fallback
```

---

## Clickability & Navigation

### Result Cards Are Fully Clickable

```jinja2
<article class="book-card" data-book-id="{{ book.BookID }}">
    <a href="{{ url_for('views.book_details', book_id=book.BookID) }}" 
       class="book-card-link"
       style="text-decoration:none;color:inherit">
        <!-- Image, title, author, stats all inside clickable link -->
    </a>
</article>
```

### Navigation Target
- **Route**: `/book/<book_id>`
- **Handler**: [book_details(book_id)](website/views.py#L1240)
- **Template**: [book_details.html](website/templates/book_details.html)
- **Shows**: Full details, reviews, user can add ratings/comments

---

## Performance Notes

### Query Optimization
- Uses `INNER JOIN` (efficient - only matches)
- Filters on indexed columns
- No subqueries
- Sorts by BookName ASC

### Database Indexes Used
- `dbo.Book.BookName` (likely indexed for searches)
- `dbo.Author.AuthorFirstName` (search optimization)
- `dbo.Author.AuthorLastName` (search optimization)
- Foreign key indexes on `AuthorID`

### Wildcard Pattern
```sql
LIKE '%' + search_term + '%'
```
- Matches anywhere in the string (flexible)
- Case-insensitive (SQL Server default)
- May require table scan for very large datasets

---

## Error Handling & Edge Cases

### Empty Search Query
```python
if not query:
    return render_template('search_results.html', user=current_user, books=[], query=query)
```
- No database query executed
- Empty results shown

### Database Connection Error
```python
except Exception as e:
    flash("Arama yapılırken hata oluştu.", category="error")
    return render_template('search_results.html', user=current_user, books=[], query=query)
```
- User sees error message
- Error logged to console for debugging

### Missing Author Information
```python
author_full = ' '.join(filter(None, [author_first.strip(), author_last.strip()]))
# If both are empty:
'AuthorFullName': author_full or 'Bilinmiyor'  # Falls back to "Unknown"
```

### Missing Book Image
```jinja2
{% if _img %}
    <!-- Display image -->
{% else %}
<div class="book-cover" style="background:#ddd; ...">
    <i class="fas fa-book"></i>  <!-- Show book icon -->
</div>
{% endif %}
```

---

## Key Code Locations

| Task | File | Lines |
|------|------|-------|
| Search logic | [views.py](website/views.py) | [477-560](website/views.py#L477-L560) |
| SQL query | [views.py](website/views.py) | [510-523](website/views.py#L510-L523) |
| Author combining | [views.py](website/views.py) | [525-527](website/views.py#L525-L527) |
| Results template | [search_results.html](website/templates/search_results.html) | all |
| Image display | [search_results.html](website/templates/search_results.html) | ~36-46 |
| Author display | [search_results.html](website/templates/search_results.html) | ~48-53 |
| Clickable link | [search_results.html](website/templates/search_results.html) | ~28-30 |

---

## Testing Checklist

- [ ] Search by book title works
- [ ] Search by author first name works
- [ ] Search by author last name works
- [ ] Combined author names display correctly
- [ ] Book cover images load and display
- [ ] Placeholder icon shows for missing images
- [ ] Rating and comment counts display
- [ ] Each result is clickable
- [ ] Clicking result navigates to book details page
- [ ] Empty search returns no results
- [ ] No results message displays when appropriate
- [ ] Error messages show on database errors
- [ ] Turkish characters display correctly (ç, ş, ı, etc.)

---

## Summary

✅ **Search Filters**: 3 criteria (Book title, Author first name, Author last name)  
✅ **Database Joins**: Book → Author → vw_AllBooks  
✅ **Displayed Fields**: Title, Author (first+last), Image, Rating, Comments  
✅ **Images**: From database path, with fallback placeholder  
✅ **Interaction**: Card-based grid with clickable links  
✅ **Navigation**: Links to book details page  
✅ **Error Handling**: Graceful fallbacks and user messages  
