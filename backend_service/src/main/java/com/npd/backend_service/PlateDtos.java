package com.npd.backend_service;

import java.util.List;

//Data transfer object(DTO)
//A record is a special kind of class designed to carry data.

//bbox stands for bounding box.
//It represents the coordinates of the detected number plate in the image.
public class PlateDtos {
//    Python → Java: PythonVisionResponse and PythonDetection.
    public record PythonVisionResponse(
            int imageWidth,
            int imageHeight,
            List<PythonDetection> detections
    ){}

    public record PythonDetection(
            String plateNumber,
            String rawText,
            Double detectionConfidence,
            Double ocrConfidence,
            List<Integer> bbox
    ){}

    //Java → Frontend: ScanResult and PlateBoxResult.
    public record ScanResult(
            int imageWidth,
            int imageHeight,
            List<PlateBoxResult> detections
    ){}

    public record PlateBoxResult(
            String plateNumber,
            Double detectionConfidence,
            Double ocrConfidence,
            List<Integer> bbox,
            boolean savedToDatabase
    ) {}
}
