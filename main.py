import os
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI()
INDEC_API_URL = "https://apis.datos.gob.ar/series/api/series"

@app.get("/sse")
async def sse_endpoint():
    # Endpoint requerido por Claude para iniciar el protocolo MCP
    return JSONResponse(content={"status": "connected", "protocol": "mcp"})

@app.post("/messages")
async def handle_mcp_message(request: Request):
    body = await request.json()
    
    # Si Claude pregunta qué herramientas tiene este conector
    if body.get("method") == "tools/list":
        return JSONResponse(content={
            "result": {
                "tools": [{
                    "name": "obtener_ipc_mensual",
                    "description": "Trae el ultimo dato oficial de inflacion (IPC) mensual publicado por el INDEC de Argentina.",
                    "input_schema": {"type": "object", "properties": {}}
                }]
            }
        })
    
    # Si Claude ejecuta la herramienta para buscar el dato
    if body.get("method") == "tools/call" and body.get("params", {}).get("name") == "obtener_ipc_mensual":
        params = {
            "ids": "148.3_INIVELG_CARS_M_0_0_13", 
            "limit": 1, # Solo nos interesa el último mes publicado
            "sort": "desc"
        }
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(INDEC_API_URL, params=params, timeout=15.0)
                data = response.json()
                
                if "data" in data and len(data["data"]) > 0:
                    fecha_mes = data["data"][0][0]
                    valor_indice = data["data"][0][1]
                    texto_retorno = f"Ultimo dato oficial INDEC disponible - Mes: {fecha_mes} | Valor del Indice IPC: {valor_indice}"
                else:
                    texto_retorno = "No se encontraron datos disponibles en la API del INDEC en este momento."
        except Exception as e:
            texto_retorno = f"Error al conectar con la API de Series de Tiempo: {str(e)}"
            
        return JSONResponse(content={
            "result": {
                "content": [{"type": "text", "text": texto_retorno}]
            }
        })

    return JSONResponse(content={"error": "Method not found"}, status_code=404)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
