# -*- coding: utf-8 -*-
"""Get Current Document File Size - Enhanced for BIM360/ACC
This script gets the file size of the current Revit document
including BIM360/ACC cloud models with cache information.
"""

__title__ = "Get File Size Pro"
__author__ = "BIM Developer"

import os
import sys
import clr
import json
from pyrevit import revit, DB, forms, script

# Add references for cloud model path handling
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')

# Get the current document and output
doc = revit.doc
output = script.get_output()

def format_file_size(size_bytes):
    """Convert bytes to human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return "{:.2f} {}".format(size_bytes, size_names[i])

def get_bim360_cache_path():
    """Get the BIM360/ACC cache directory path"""
    try:
        # Common BIM360 cache locations
        username = os.environ.get('USERNAME', '')
        cache_paths = [
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Autodesk', 'Revit', 'Autodesk Revit 2024', 'CollaborationCache'),
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Autodesk', 'Revit', 'Autodesk Revit 2023', 'CollaborationCache'),
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Autodesk', 'Revit', 'Autodesk Revit 2022', 'CollaborationCache'),
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Autodesk', 'Revit', 'Autodesk Revit 2025', 'CollaborationCache'),
        ]
        
        # Find existing cache directory
        for cache_path in cache_paths:
            if os.path.exists(cache_path):
                return cache_path
        
        return None
    except Exception as e:
        output.print_md("❌ **Error getting cache path**: {}".format(str(e)))
        return None

def find_cached_model_file(project_guid, model_guid, cache_base_path):
    """Find the cached model file using project and model GUIDs"""
    try:
        if not cache_base_path or not os.path.exists(cache_base_path):
            return None, 0
        
        output.print_md("🔍 **Searching cache directory**: `{}`".format(cache_base_path))
        
        # Search for the model in cache structure
        # BIM360 cache structure: CollaborationCache/ProjectGUID/ModelGUID/
        project_cache_path = os.path.join(cache_base_path, str(project_guid))
        
        if os.path.exists(project_cache_path):
            output.print_md("✅ **Found project cache**: `{}`".format(project_cache_path))
            
            model_cache_path = os.path.join(project_cache_path, str(model_guid))
            
            if os.path.exists(model_cache_path):
                output.print_md("✅ **Found model cache**: `{}`".format(model_cache_path))
                
                # Look for .rvt files in the model cache directory
                for root, dirs, files in os.walk(model_cache_path):
                    for file in files:
                        if file.lower().endswith('.rvt'):
                            file_path = os.path.join(root, file)
                            file_size = os.path.getsize(file_path)
                            output.print_md("📄 **Found cached model**: `{}`".format(file))
                            return file_path, file_size
        
        # Alternative search - look for any .rvt files with matching GUID patterns
        output.print_md("🔍 **Performing alternative search in cache...**")
        for root, dirs, files in os.walk(cache_base_path):
            for file in files:
                if file.lower().endswith('.rvt'):
                    file_path = os.path.join(root, file)
                    # Check if the path contains our GUIDs
                    if str(project_guid) in file_path or str(model_guid) in file_path:
                        file_size = os.path.getsize(file_path)
                        output.print_md("📄 **Found potential match**: `{}`".format(file))
                        return file_path, file_size
        
        return None, 0
        
    except Exception as e:
        output.print_md("❌ **Error searching cache**: {}".format(str(e)))
        return None, 0

def get_cloud_model_info():
    """Get cloud model information including GUIDs"""
    try:
        central_path = doc.GetWorksharingCentralModelPath()
        
        if central_path is None:
            return None
        
        # Check if it's a cloud path
        if hasattr(central_path, 'CloudPath'):
            cloud_path = central_path.CloudPath
            server_location = central_path.CentralServerLocation
            
            output.print_md("🌐 **Cloud Path Detected**: `{}`".format(server_location))
            
            # Extract GUIDs from the cloud path
            path_parts = server_location.split('/')
            project_guid = None
            model_guid = None
            
            # BIM360/ACC URLs typically contain GUIDs
            for i, part in enumerate(path_parts):
                if 'projects' in part.lower() and i + 1 < len(path_parts):
                    project_guid = path_parts[i + 1]
                elif 'folders' in part.lower() and i + 1 < len(path_parts):
                    model_guid = path_parts[i + 1]
                elif len(part) == 36 and '-' in part:  # GUID format
                    if project_guid is None:
                        project_guid = part
                    elif model_guid is None:
                        model_guid = part
            
            return {
                'is_cloud': True,
                'server_location': server_location,
                'project_guid': project_guid,
                'model_guid': model_guid,
                'cloud_path': str(cloud_path) if cloud_path else None
            }
        
        return {
            'is_cloud': False,
            'server_location': central_path.CentralServerLocation if hasattr(central_path, 'CentralServerLocation') else None
        }
        
    except Exception as e:
        output.print_md("❌ **Error getting cloud info**: {}".format(str(e)))
        return None

def get_document_info():
    """Get comprehensive document information"""
    try:
        output.print_md("## 🔍 Step 1: Analyzing Document")
        
        # Basic document info
        file_name = doc.Title if doc.Title else "Untitled"
        output.print_md("📄 **File Name**: `{}`".format(file_name))
        
        # Check if it's a project or family
        is_family = doc.IsFamilyDocument
        doc_type = "Family" if is_family else "Project"
        output.print_md("📋 **Document Type**: **{}**".format(doc_type))
        
        # Check if document is saved
        if not doc.IsWorkshared and doc.PathName == "":
            output.print_md("⚠️ **Status**: Document is not saved yet")
            return {
                'filename': file_name,
                'type': doc_type,
                'is_cloud': False,
                'is_saved': False
            }, None
        
        output.print_md("## 🔍 Step 2: Determining Location (Cloud vs Local)")
        
        # Check if it's workshared
        if doc.IsWorkshared:
            output.print_md("🔗 **Worksharing**: Enabled")
            
            # Get cloud model information
            cloud_info = get_cloud_model_info()
            
            if cloud_info and cloud_info.get('is_cloud', False):
                output.print_md("☁️ **Location**: **Cloud (BIM360/ACC)**")
                
                output.print_md("## 🔍 Step 3: Cloud Model Analysis")
                
                project_guid = cloud_info.get('project_guid')
                model_guid = cloud_info.get('model_guid')
                
                output.print_md("🆔 **Project GUID**: `{}`".format(project_guid or 'Not found'))
                output.print_md("🆔 **Model GUID**: `{}`".format(model_guid or 'Not found'))
                
                output.print_md("## 🔍 Step 4: Finding Cache Location")
                
                # Find cache location
                cache_base_path = get_bim360_cache_path()
                if cache_base_path:
                    output.print_md("📂 **Cache Base Path**: `{}`".format(cache_base_path))
                    
                    # Find the actual cached file
                    if project_guid and model_guid:
                        cached_file_path, file_size = find_cached_model_file(project_guid, model_guid, cache_base_path)
                        
                        return {
                            'filename': file_name,
                            'type': doc_type,
                            'is_cloud': True,
                            'is_saved': True,
                            'server_location': cloud_info.get('server_location'),
                            'project_guid': project_guid,
                            'model_guid': model_guid,
                            'cache_base_path': cache_base_path,
                            'cached_file_path': cached_file_path,
                            'size_bytes': file_size,
                            'size_formatted': format_file_size(file_size) if file_size > 0 else 'Not found'
                        }, None
                else:
                    output.print_md("❌ **Cache Location**: Not found")
                
                return {
                    'filename': file_name,
                    'type': doc_type,
                    'is_cloud': True,
                    'is_saved': True,
                    'server_location': cloud_info.get('server_location'),
                    'project_guid': project_guid,
                    'model_guid': model_guid,
                    'cache_base_path': None,
                    'size_bytes': 0,
                    'size_formatted': 'Cache not found'
                }, None
            else:
                # Local workshared file
                output.print_md("🏠 **Location**: **Local Network**")
                
                output.print_md("## 🔍 Step 3: Local File Analysis")
                
                file_path = doc.PathName
                if not file_path and cloud_info:
                    file_path = cloud_info.get('server_location')
                
                output.print_md("📁 **Path Location**: `{}`".format(file_path or 'Not found'))
                
                if file_path and os.path.exists(file_path):
                    file_size = os.path.getsize(file_path)
                    return {
                        'filename': file_name,
                        'type': doc_type,
                        'is_cloud': False,
                        'is_saved': True,
                        'path': file_path,
                        'size_bytes': file_size,
                        'size_formatted': format_file_size(file_size)
                    }, None
                else:
                    return {
                        'filename': file_name,
                        'type': doc_type,
                        'is_cloud': False,
                        'is_saved': True,
                        'path': file_path,
                        'size_bytes': 0,
                        'size_formatted': 'File not accessible'
                    }, "File path not accessible"
        else:
            # Local non-workshared file
            output.print_md("🔗 **Worksharing**: Disabled")
            output.print_md("🏠 **Location**: **Local**")
            
            output.print_md("## 🔍 Step 3: Local File Analysis")
            
            file_path = doc.PathName
            output.print_md("📁 **Path Location**: `{}`".format(file_path or 'Not saved'))
            
            if file_path and os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                return {
                    'filename': file_name,
                    'type': doc_type,
                    'is_cloud': False,
                    'is_saved': True,
                    'path': file_path,
                    'size_bytes': file_size,
                    'size_formatted': format_file_size(file_size)
                }, None
            else:
                return {
                    'filename': file_name,
                    'type': doc_type,
                    'is_cloud': False,
                    'is_saved': False,
                    'path': file_path,
                    'size_bytes': 0,
                    'size_formatted': 'Not saved'
                }, "File not saved or not accessible"
        
    except Exception as e:
        return None, "Error getting document information: {}".format(str(e))

def main():
    """Main function to execute the script"""
    
    # Print header
    output.print_md("# 📊 Document File Size Analysis")
    output.print_md("*Enhanced for BIM360/ACC Cloud Models*")
    output.print_md("---")
    
    # Get document information with step-by-step printing
    doc_info, error = get_document_info()
    
    if error:
        output.print_md("## ❌ Error")
        output.print_md("**{}**".format(error))
        return
    
    output.print_md("---")
    output.print_md("## 📋 Final Results")
    
    # Create summary table
    summary_data = [['Property', 'Value']]
    
    summary_data.append(['File Name', doc_info.get('filename', 'Unknown')])
    summary_data.append(['Document Type', doc_info.get('type', 'Unknown')])
    summary_data.append(['Location Type', 'Cloud (BIM360/ACC)' if doc_info.get('is_cloud') else 'Local'])
    
    if doc_info.get('is_cloud'):
        summary_data.append(['Project GUID', doc_info.get('project_guid', 'Not found')])
        summary_data.append(['Model GUID', doc_info.get('model_guid', 'Not found')])
        if doc_info.get('cache_base_path'):
            summary_data.append(['Cache Location', doc_info.get('cache_base_path')])
        if doc_info.get('cached_file_path'):
            summary_data.append(['Cached File', os.path.basename(doc_info.get('cached_file_path'))])
    else:
        if doc_info.get('path'):
            summary_data.append(['File Path', doc_info.get('path')])
    
    summary_data.append(['File Size', doc_info.get('size_formatted', 'Unknown')])
    if doc_info.get('size_bytes', 0) > 0:
        summary_data.append(['Size (bytes)', '{:,}'.format(doc_info.get('size_bytes'))])
    
    output.print_table(
        table_data=summary_data,
        title="Document Summary",
        columns=['Property', 'Value']
    )
    
    # Print completion message
    output.print_md("---")
    if doc_info.get('size_bytes', 0) > 0:
        output.print_md("✅ **Analysis completed successfully!**")
    else:
        output.print_md("⚠️ **Analysis completed with warnings - file size could not be determined**")

# Execute the main function
if __name__ == '__main__':
    main()