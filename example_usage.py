"""
Example usage of the Print Job Capture System.
Demonstrates complete workflow from spool detection to PDF conversion.
"""
import os
import sys
import time
import logging
import tempfile
from pathlib import Path
from datetime import datetime

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from service.job_monitor import JobMonitor
from core.job_metadata import JobMetadata, PrintFormat, JobStatus


def setup_logging():
    """Set up logging for the example."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('print_capture.log')
        ]
    )


def create_sample_print_files(temp_dir):
    """Create sample print job files for testing."""
    sample_files = []
    
    # Create EMF file (GDI/Office)
    emf_file = os.path.join(temp_dir, "word_document.emf")
    with open(emf_file, 'wb') as f:
        # Mock EMF header
        f.write(b'EMF\x00\x00\x01\x00\x00\x00')  # EMF magic bytes
        f.write(b'\\x00' * 1024)  # Mock EMF content
    sample_files.append(emf_file)
    
    # Create XPS file (UWP/Photos)
    xps_file = os.path.join(temp_dir, "photo.xps")
    with open(xps_file, 'wb') as f:
        # Mock XPS (ZIP-based format)
        f.write(b'PK\\x03\\x04')  # ZIP magic bytes (XPS is ZIP-based)
        f.write(b'\\x00' * 2048)  # Mock XPS content
    sample_files.append(xps_file)
    
    # Create PDF file
    pdf_file = os.path.join(temp_dir, "document.pdf")
    with open(pdf_file, 'wb') as f:
        # Proper PDF header
        f.write(b'%PDF-1.4\\n')
        f.write(b'1 0 obj\\n<< /Type /Catalog /Pages 2 0 R >>\\nendobj\\n')
        f.write(b'2 0 obj\\n<< /Type /Pages /Count 1 >>\\nendobj\\n')
        f.write(b'3 0 obj\\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\\nendobj\\n')
        f.write(b'xref\\n0 4\\n0000000000 65535 f \\n')
        f.write(b'trailer\\n<< /Size 4 /Root 1 0 R >>\\nstartxref\\n50\\n%%EOF')
    sample_files.append(pdf_file)
    
    return sample_files


def custom_output_handler(job_metadata: JobMetadata):
    """Custom output handler for processing completed jobs."""
    print(f"\\n🎉 Job completed successfully!")
    print(f"   ID: {job_metadata.job_id}")
    print(f"   Source: {job_metadata.source_app}")
    print(f"   Format: {job_metadata.format.value}")
    print(f"   Pages: {job_metadata.page_count}")
    print(f"   Output: {job_metadata.converted_pdf_path}")
    
    # Additional processing could be done here
    # - Send to document management system
    # - Archive original files
    # - Trigger OCR processing
    # - Send notifications


def demonstrate_basic_usage():
    """Demonstrate basic print job capture usage."""
    print("🚀 Print Job Capture System - Basic Usage Demo")
    print("=" * 50)
    
    # Set up temporary directories
    temp_dir = tempfile.mkdtemp(prefix="print_capture_demo_")
    output_dir = os.path.join(temp_dir, "captured_jobs")
    
    print(f"📁 Working directory: {temp_dir}")
    
    # Create sample print files
    print("\\n📄 Creating sample print job files...")
    sample_files = create_sample_print_files(temp_dir)
    for file_path in sample_files:
        print(f"   Created: {os.path.basename(file_path)}")
    
    # Create job monitor with custom output handler
    print("\\n🔧 Initializing Job Monitor...")
    monitor = JobMonitor(
        output_dir=output_dir,
        temp_dir=temp_dir,
        max_concurrent_jobs=2,
        retry_attempts=2,
        job_timeout_seconds=60,
        output_handler=custom_output_handler
    )
    
    try:
        # Start monitoring (in real usage, this would monitor the Windows spooler)
        print("\\n👁️ Starting job monitor...")
        monitor.start_monitoring()
        
        # Simulate job detection by processing sample files
        print("\\n🔍 Processing sample print jobs...")
        processed_count = 0
        
        for file_path in sample_files:
            try:
                print(f"\\n   Processing: {os.path.basename(file_path)}")
                
                # Use capture factory directly (simulates spool watcher detection)
                metadata = monitor.capture_factory.process_file(file_path)
                if metadata:
                    # Simulate conversion
                    output_pdf = os.path.join(output_dir, f"converted_{os.path.basename(file_path)}.pdf")
                    success = monitor.capture_factory.convert_to_pdf(file_path, output_pdf)
                    
                    if success:
                        metadata.mark_completed(output_pdf)
                        custom_output_handler(metadata)
                        processed_count += 1
                    else:
                        metadata.mark_failed("Conversion failed")
                        print(f"   ❌ Failed to convert {os.path.basename(file_path)}")
                
            except Exception as e:
                print(f"   ❌ Error processing {os.path.basename(file_path)}: {e}")
        
        # Show final statistics
        print("\\n📊 Final Statistics:")
        status = monitor.get_status()
        print(f"   Jobs detected: {status['stats']['jobs_detected']}")
        print(f"   Jobs processed: {status['stats']['jobs_processed']}")
        print(f"   Jobs completed: {status['stats']['jobs_completed']}")
        print(f"   Jobs failed: {status['stats']['jobs_failed']}")
        
        print(f"\\n✅ Successfully processed {processed_count}/{len(sample_files)} jobs")
        
        # List output files
        if os.path.exists(output_dir):
            output_files = [f for f in os.listdir(output_dir) if f.endswith('.pdf')]
            print(f"\\n📋 Generated {len(output_files)} output files:")
            for output_file in output_files:
                output_path = os.path.join(output_dir, output_file)
                file_size = os.path.getsize(output_path)
                print(f"   📄 {output_file} ({file_size} bytes)")
        
    except KeyboardInterrupt:
        print("\\n🛑 Demo interrupted by user")
    except Exception as e:
        print(f"\\n❌ Demo failed: {e}")
    finally:
        print("\\n🛑 Stopping monitor...")
        monitor.stop_monitoring()
        
        # Clean up
        print("\\n🧹 Cleaning up...")
        import shutil
        try:
            shutil.rmtree(temp_dir)
            print(f"   Removed temp directory: {temp_dir}")
        except Exception as e:
            print(f"   Warning: Could not remove temp directory: {e}")


def demonstrate_advanced_features():
    """Demonstrate advanced features of the system."""
    print("\\n\\n🔬 Advanced Features Demo")
    print("=" * 30)
    
    temp_dir = tempfile.mkdtemp(prefix="print_capture_advanced_")
    output_dir = os.path.join(temp_dir, "captured_jobs")
    
    try:
        # Create monitor with advanced configuration
        monitor = JobMonitor(
            output_dir=output_dir,
            temp_dir=temp_dir,
            max_concurrent_jobs=5,  # Higher concurrency
            retry_attempts=3,       # More retries
            retry_delay_seconds=10, # Longer retry delay
            job_timeout_seconds=120 # Longer timeout
        )
        
        print("🔧 Advanced configuration:")
        print(f"   Max concurrent jobs: {monitor.max_concurrent_jobs}")
        print(f"   Retry attempts: {monitor.retry_attempts}")
        print(f"   Retry delay: {monitor.retry_delay_seconds}s")
        print(f"   Job timeout: {monitor.job_timeout_seconds}s")
        
        # Demonstrate job status tracking
        print("\\n📊 Job status tracking:")
        
        # Create a few jobs and simulate different states
        for i in range(3):
            metadata = JobMetadata(
                source_app=f"Test App {i+1}",
                timestamp=datetime.now(),
                page_count=i+1,
                original_width_mm=210.0,
                original_height_mm=297.0,
                format=PrintFormat.PDF,
                file_path=f"/test/file_{i}.pdf"
            )
            
            # Simulate different states
            if i == 0:
                metadata.mark_completed(f"/output/completed_{i}.pdf")
                monitor.completed_jobs[metadata.job_id] = metadata
            elif i == 1:
                metadata.mark_failed("Simulated error")
                monitor.failed_jobs[metadata.job_id] = metadata
            else:
                metadata.update_status(JobStatus.PROCESSING)
                monitor.active_jobs[metadata.job_id] = metadata
        
        # Show job lists
        print(f"   Active jobs: {len(monitor.get_active_jobs())}")
        print(f"   Completed jobs: {len(monitor.get_completed_jobs())}")
        print(f"   Failed jobs: {len(monitor.get_failed_jobs())}")
        
        # Demonstrate retry functionality
        failed_jobs = monitor.get_failed_jobs()
        if failed_jobs:
            failed_job = failed_jobs[0]
            print(f"\\n🔄 Retrying failed job: {failed_job.job_id}")
            success = monitor.retry_failed_job(failed_job.job_id)
            print(f"   Retry {'successful' if success else 'failed'}")
        
        # Show comprehensive status
        status = monitor.get_status()
        print("\\n📈 Comprehensive status:")
        for key, value in status.items():
            if isinstance(value, dict):
                print(f"   {key}:")
                for subkey, subvalue in value.items():
                    print(f"     {subkey}: {subvalue}")
            else:
                print(f"   {key}: {value}")
        
        print("\\n✅ Advanced features demo completed")
        
    finally:
        # Clean up
        import shutil
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass


def main():
    """Run the complete demonstration."""
    setup_logging()
    
    try:
        demonstrate_basic_usage()
        demonstrate_advanced_features()
        
        print("\\n\\n🎉 Demo completed successfully!")
        print("\\nNext steps:")
        print("1. Configure Windows Print Spooler directories")
        print("2. Set up virtual printer to output to monitored directories")
        print("3. Integrate with your document management system")
        print("4. Customize output handler for your workflow")
        
    except KeyboardInterrupt:
        print("\\n\\n👋 Demo interrupted. Goodbye!")
    except Exception as e:
        print(f"\\n\\n❌ Demo failed: {e}")
        logging.error(f"Demo failed: {e}", exc_info=True)


if __name__ == "__main__":
    main()