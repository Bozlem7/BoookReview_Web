//home sayfasında oluşturulan notu silmek için java script kodu gerekli ve onu bağlıyoruz şimdi
// base.htmldeki yere atıfta bulunarak yapacağız 
/* 
 <script type="text/javascript" src="{{ url_for('static', filename='index.js') }}"></script>
*/
function deleteNote(noteId) {
    fetch("/delete-note", {
        method: "POST",
        body: JSON.stringify({ noteId: noteId }),
        headers: {
            "Content-Type": "application/json"
        }
    }).then((_res) => {
        window.location.href = "/";
    });
}
//silmek için basit bir istektir
