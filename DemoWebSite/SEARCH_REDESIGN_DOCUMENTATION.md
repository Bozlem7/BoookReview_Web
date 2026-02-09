# Search Function Redesign Documentation

## Overview
The search functionality has been completely redesigned to provide better filtering, proper database joins, and an improved user interface with book cover images displayed for each search result.

---

## Backend Changes (views.py)

### Previous Implementation
**File**: [website/views.py](website/views.py#L477-L540)

**Old SQL Query**:
```sql
SELECT
    BookID,
    BookName,
    BookAuthor,
    BookImagePath,
    AverageScore,
    CommentCount
FROM dbo.vw_AllBooks
WHERE BookName LIKE ? OR BookAuthor LIKE ?
ORDER BY BookName ASC
```

**Limitations**:
- Used a single `BookAuthor` field (combined first + last name)
- No direct join to the Author table
- Limited filtering capabilities
- Could not search separately by first name or last name

---

### New Implementation

**File**: [website/views.py](website/views.py#L477-L560)

#### SQL Query with Proper JOINs
```sql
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
```

#### Filtering Criteria
The search now filters results based on **three separate conditions**:

1. **Book Title (Partial Match)**
   - Column: `b.BookName`
   - Uses: `LIKE %query%`
   - Example: Searching "Harry" finds "Harry Potter and the Sorcerer's Stone"

2. **Author First Name (Partial Match)**
   - Column: `a.AuthorFirstName`
   - Uses: `LIKE %query%`
   - Example: Searching "J.K." finds books by "J.K. Rowling"

3. **Author Last Name (Partial Match)**
   - Column: `a.AuthorLastName`
   - Uses: `LIKE %query%`
   - Example: Searching "Rowling" finds all books by authors with surname "Rowling"

#### Query Behavior
- Returns **all matching records** that satisfy ANY of the three conditions
- Results are joined with `vw_AllBooks` to include rating and comment data
- Results are sorted alphabetically by book title

#### Selected Columns Returned
| Column | Source | Purpose |
|--------|--------|---------|
| `BookID` | Book table | Unique identifier for the book |
| `BookTitle` | Book table | Display book name in results |
| `AuthorFirstName` | Author table | Display author's first name |
| `AuthorLastName` | Author table | Display author's last name |
| `BookImagePath` | Book table | Display book cover image |
| `AverageScore` | vw_AllBooks view | Display rating (e.g., ★ 4.5) |
| `CommentCount` | vw_AllBooks view | Display number of reviews |

---

## Frontend Changes (search_results.html)

### Previous Template
**File**: [website/templates/search_results.html](website/templates/search_results.html)

**Displayed**:
- Book name (single field)
- Combined author name
- Image placeholder handling

### New Template
**File**: [website/templates/search_results.html](website/templates/search_results.html)

**Enhancements**:

1. **Book Cover Image Display**
   - Images are fetched from database (`BookImagePath`)
   - Proper path handling for both absolute and relative paths
   - Fallback to book icon if image is missing
   - Images are clickable and link to book details page

2. **Enhanced Metadata Display**
   - **Book Title**: Displayed prominently in card header
   - **Author Information**: Shows full author name (FirstName + LastName)
     - Falls back to "Bilinmiyor" (Unknown) if author info is missing
   - **Rating**: Shows average score with star icon (e.g., ★ 4.5)
   - **Review Count**: Shows number of user comments/reviews

3. **Improved Interaction**
   - Each result card is fully clickable
   - Click anywhere on the card to view book details
   - Links to [book_details](website/views.py#L1240) page using `book_id` parameter

4. **Layout**
   - Uses responsive grid layout (`cards-grid` class)
   - Each book displays as a card with image, title, author, and stats
   - Clean, organized visual hierarchy

---

## Data Flow Diagram

```
User Input (Search Query)
       ↓
[Search Function in views.py]
       ↓
SQL Query with 3 LIKE conditions
       ↓
[Book table JOIN Author table JOIN vw_AllBooks]
       ↓
Return: BookID, BookTitle, AuthorFirstName, AuthorLastName, 
        BookImagePath, AverageScore, CommentCount
       ↓
Python Backend: Process and format data
       ↓
Pass to Template: {
    'BookID': int,
    'BookTitle': str,
    'AuthorFirstName': str,
    'AuthorLastName': str,
    'AuthorFullName': str (combined),
    'BookImagePath': str (processed path),
    'AverageScore': float,
    'CommentCount': int
}
       ↓
[search_results.html Template]
       ↓
Render Grid of Book Cards with:
- Cover images (from BookImagePath)
- Title and author names
- Rating and review count
- Link to book details page
       ↓
User Views Results and Clicks to See Details
```

---

## Example Search Results

### Search Query: "harry"

**Database Query Execution**:
```sql
WHERE b.BookName LIKE '%harry%' 
   OR a.AuthorFirstName LIKE '%harry%' 
   OR a.AuthorLastName LIKE '%harry%'
```

**Potential Results** (All that match):
1. "Harry Potter and the Sorcerer's Stone" by J.K. Rowling
   - Matches: `b.BookName LIKE '%harry%'` ✓
2. "Harry Potter and the Chamber of Secrets" by J.K. Rowling
   - Matches: `b.BookName LIKE '%harry%'` ✓
3. Any other book by an author with "Harry" in their name
   - Matches: `a.AuthorFirstName LIKE '%harry%'` ✓

---

## Image Path Handling

### Backend Processing (views.py)
```python
image_path = getattr(r, 'BookImagePath', None)
if image_path:
    image_path = os.path.basename(image_path)  # Extract filename
    if not image_path.startswith(('http://', 'https://', '/')):
        image_path = f"/static/images/books/{image_path}"
```

### Frontend Rendering (search_results.html)
```jinja2
{% if _img %}
    {% if _img.startswith('http') or _img.startswith('/static/') %}
    <img class="book-cover" src="{{ _img }}" alt="{{ book.BookTitle }} kapağı">
    {% else %}
    <img class="book-cover" src="{{ url_for('static', filename='images/books/' ~ _img) }}"
        alt="{{ book.BookTitle }} kapağı">
    {% endif %}
{% else %}
<div class="book-cover" style="background:#ddd; ...">
    <i class="fas fa-book" style="font-size:60px;color:#999"></i>
</div>
{% endif %}
```

### Supported Image Paths
✅ Absolute HTTP/HTTPS URLs: `https://example.com/book.jpg`  
✅ Relative paths in static folder: `/static/images/books/book.jpg`  
✅ Filenames only: `book.jpg` (automatically prefixed)  
✅ Missing images: Displays book icon fallback  

---

## Clickable Results & Navigation

### Each Result is Clickable
```jinja2
<a href="{{ url_for('views.book_details', book_id=book.BookID) }}" 
   class="book-card-link"
   style="text-decoration:none;color:inherit">
   <!-- All content inside is clickable -->
</a>
```

### Redirects To
- **Route**: `/book/<book_id>`
- **Function**: [book_details()](website/views.py#L1240)
- **Page**: [book_details.html](website/templates/book_details.html)
- **Shows**: Full book details, reviews, rating form, etc.

---

## Database Schema Used

### Tables Referenced

**dbo.Book**
```
BookID (PK)
BookName
AuthorID (FK)
BookImagePath
...
```

**dbo.Author**
```
AuthorID (PK)
AuthorFirstName
AuthorLastName
...
```

**dbo.vw_AllBooks** (View)
```
BookID
BookName
BookAuthor
BookImagePath
AverageScore
CommentCount
...
```

### JOIN Logic
```sql
Book (b)
    ↓ (ON b.AuthorID = a.AuthorID)
Author (a)
    ↓ (ON b.BookID = ab.BookID)
vw_AllBooks (ab)
```

---

## Performance Considerations

- **Index Usage**: Queries leverage indexes on:
  - `dbo.Book.BookName`
  - `dbo.Author.AuthorFirstName`
  - `dbo.Author.AuthorLastName`
  - Foreign key indexes

- **LIKE Wildcards**: Both leading and trailing `%` wildcards
  - Enables partial matches but may use table scans
  - Acceptable for user search workloads

- **Caching**: No caching implemented (search is always fresh)

---

## Error Handling

**Backend Errors**:
- Try-except blocks catch database connection issues
- Flash message shown to user: "Arama yapılırken hata oluştu."
- Error logged to console for debugging

**Image Loading Errors**:
- Failed image loads show book icon placeholder
- No JavaScript errors

**Empty Results**:
- Empty state displayed with helpful message
- Link to home page provided

---

## Testing Scenarios

### Test Case 1: Search by Book Title
**Query**: "Python"  
**Expected**: All Python programming books  
**Filter Used**: `b.BookName LIKE '%Python%'`

### Test Case 2: Search by Author First Name
**Query**: "George"  
**Expected**: All books by authors with first name "George"  
**Filter Used**: `a.AuthorFirstName LIKE '%George%'`

### Test Case 3: Search by Author Last Name
**Query**: "Martin"  
**Expected**: All books by authors with surname "Martin"  
**Filter Used**: `a.AuthorLastName LIKE '%Martin%'`

### Test Case 4: Empty Search
**Query**: "" (empty)  
**Expected**: Empty state message  
**Behavior**: No database query executed

### Test Case 5: No Results
**Query**: "xyzabc123"  
**Expected**: "Sonuç bulunamadı" message  
**Behavior**: Query returns 0 rows

### Test Case 6: Images Display
**Query**: Any query returning results  
**Expected**: All book cover images displayed correctly  
**Verify**: Check browser network tab for image requests

---

## Summary of Improvements

| Aspect | Before | After |
|--------|--------|-------|
| **Filtering** | Only title + combined author | Title + separate first/last names |
| **Database Join** | View-based (vw_AllBooks) | Explicit JOIN: Book → Author → vw_AllBooks |
| **Author Display** | Single combined field | Separate first and last names |
| **Images** | Template-based handling | Database + template handling |
| **Results Format** | Simple list | Card grid with images |
| **User Experience** | Basic search | Rich visual results with clickable cards |
| **Partial Matching** | 2 conditions | 3 conditions (title + first name + last name) |

---

## Files Modified

1. [website/views.py](website/views.py#L477-L560) - Search function with new SQL query
2. [website/templates/search_results.html](website/templates/search_results.html) - Enhanced results template

## Files Not Modified (But Used)
- [website/database.py](website/database.py) - Database connection (unchanged)
- [website/templates/book_details.html](website/templates/book_details.html) - Navigation target (unchanged)

---

## Next Steps (Optional Enhancements)

1. **Add Search Filters**: Genre, publication date, rating threshold
2. **Add Pagination**: Limit results per page for large result sets
3. **Add Relevance Sorting**: Boost exact matches over partial matches
4. **Add Search History**: Remember previous searches for quick access
5. **Add Advanced Search**: Form-based filters for title, author, genre separately
6. **Add Autocomplete**: Dropdown suggestions while typing

---

## Contact & Support
For questions or issues with the search functionality, refer to the inline comments in:
- [website/views.py search() function](website/views.py#L477)
- [website/templates/search_results.html](website/templates/search_results.html)
