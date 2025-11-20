import asyncio
from services.vector_store_service import vector_store_service

async def check_docs():
    await vector_store_service._ensure_initialized()
    stats = await vector_store_service.get_collection_stats()
    print(f'Total documents: {stats["total_documents"]}')
    
    # Get a sample document
    collection = vector_store_service._collection
    sample_doc = collection.find_one()
    if sample_doc:
        print(f'Sample document keys: {list(sample_doc.keys())}')
        print(f'Sample story_id: {sample_doc.get("story_id", "NOT FOUND")}')
        print(f'Sample project_name: {sample_doc.get("project_name", "NOT FOUND")}')
        print(f'Sample storyId: {sample_doc.get("storyId", "NOT FOUND")}')
        print(f'Sample projectName: {sample_doc.get("projectName", "NOT FOUND")}')
    else:
        print('No documents found')

asyncio.run(check_docs())
