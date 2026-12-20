package com.npd.backend_service;
import com.npd.backend_service.PlateDtos.ScanResult;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import java.io.IOException;
import java.util.List;
//PlateDetectionController
//act as a bridge between frontend (browser) and the Java backend (Spring Boot).


@RestController    //This controller can receive img and return the detection results(JSON).
@RequestMapping("/api/plates")   //The base URL for all the endpoints inside this controller
@CrossOrigin(origins = "http://localhost:3000") //Allow only from this frontend to send request
public class PlateDetectionController {
    private final PlateDetectionService service;

    public PlateDetectionController(PlateDetectionService service)  {
        this.service=service;
    }

//    POST Receives an image from the frontend,
//    sends it to the Service for processing, and returns the scanning results.
//    POST http://localhost:8080/api/plates/scan
//    The frontend will send an HTTP POST request to this URL when it wants to scan an image.
    @PostMapping("/scan")
    public ResponseEntity<ScanResult> scanImage(@RequestParam("file") MultipartFile file)
            throws IOException{
        //Controller receives the image from the frontend using the field name "file"
        //ResponseEntity.badRequest() → Creates an HTTP 400 Bad Request response.
        //build() → Finalizes that response so it can be returned.
        if (file.isEmpty()) {
            return ResponseEntity.badRequest().build();
        }

        //If the image is valid, process it and return the detection results to the frontend.
        return ResponseEntity.ok(service.processFrame(file));
    }
//    Retrieves the recently saved number plate detections from the database.
    @GetMapping
    public List<PlateDetection> listSavedPlates() {
        return service.getRecentDetection();
    }
}
