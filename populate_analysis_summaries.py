"""
Script to populate analysis_summary fields for testing purposes
"""
import asyncio
import sys
sys.path.append('.')
from services.vector_store_service import vector_store_service

async def populate_analysis_summaries():
    """Add sample analysis_summary data to documents"""
    try:
        await vector_store_service._ensure_initialized()
        
        # Get all documents
        docs = list(vector_store_service._collection.find({}))
        print(f"Found {len(docs)} documents")
        
        updated_count = 0
        
        for doc in docs:
            story_id = doc.get("story_id", "UNKNOWN")
            summary = doc.get("summary", "")
            text = doc.get("text", "")
            
            # Check if analysis_summary already exists and is not empty
            existing_analysis = doc.get("analysis_summary", "")
            if existing_analysis and existing_analysis.strip():
                print(f"Skipping {story_id} - already has analysis_summary")
                continue
            
            # Generate a sample analysis summary based on the story content
            if "dashboard" in text.lower():
                if "doctor" in text.lower():
                    analysis_summary = "This story focuses on doctor dashboard functionality, requiring real-time data loading and user authentication integration. Critical for healthcare workflow efficiency."
                elif "consultant" in text.lower():
                    analysis_summary = "Consultant dashboard feature requiring patient data aggregation and role-based access controls. Important for clinical decision-making workflows."
                elif "secretary" in text.lower():
                    analysis_summary = "Administrative dashboard functionality for healthcare secretaries. Involves scheduling systems and patient management workflows."
                elif "nurse" in text.lower():
                    analysis_summary = "Nursing dashboard for patient care management. Requires integration with patient monitoring systems and care protocols."
                else:
                    analysis_summary = "General dashboard functionality requiring data visualization and user interface considerations. Part of healthcare management system."
            elif "patient" in text.lower():
                analysis_summary = "Patient-related functionality requiring HIPAA compliance and secure data handling. Critical for patient care and medical record management."
            else:
                analysis_summary = f"Healthcare system functionality for {summary}. Requires integration with core healthcare workflows and compliance considerations."
            
            # Update the document
            result = vector_store_service._collection.update_one(
                {"_id": doc["_id"]},
                {"$set": {"analysis_summary": analysis_summary}}
            )
            
            if result.modified_count > 0:
                updated_count += 1
                print(f"Updated {story_id}: Added analysis_summary")
        
        print(f"\nCompleted: Updated {updated_count} documents with analysis_summary")
        
        # Show a sample to verify
        print("\nSample documents after update:")
        sample_docs = list(vector_store_service._collection.find().limit(3))
        for i, doc in enumerate(sample_docs):
            print(f"Document {i+1}:")
            print(f"  Story ID: {doc.get('story_id', 'UNKNOWN')}")
            print(f"  Summary: {doc.get('summary', 'N/A')}")
            print(f"  Analysis Summary: {doc.get('analysis_summary', 'N/A')[:100]}...")
            print()
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(populate_analysis_summaries())
