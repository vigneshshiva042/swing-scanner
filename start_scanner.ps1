Set-Location 'C:\Users\Vignesh.Selvaraju\OneDrive - Apexon\Desktop\Swing Setup'
& 'C:\Users\Vignesh.Selvaraju\AppData\Local\Programs\Python\Python312\python.exe' -m pip install -r requirements.txt | Out-Null
Start-Process -FilePath 'C:\Users\Vignesh.Selvaraju\AppData\Local\Programs\Python\Python312\Scripts\streamlit.exe' -ArgumentList 'run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501' -WindowStyle Hidden
