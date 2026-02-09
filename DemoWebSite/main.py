# -*- coding: utf-8 -*-
from website import create_app
#bu işlem web siteyi bizim için bir paket haline getirir
app = create_app()

#ana dosya olarak çalıştırıldığında uygulamayı başlatır
#import ise çalıştırmaz 
#geliştirme suncusunu başlatır
if __name__ == '__main__':
    app.run(debug=True)

#en son ekleneceklerin database kısmı yazılacak bir adet procesudere eklenecek
#favoriler kısmında sadece kiişinin kendi beğendikleri olacak8kiüllıŞ