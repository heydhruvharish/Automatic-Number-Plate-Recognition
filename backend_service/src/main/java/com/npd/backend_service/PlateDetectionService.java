package com.npd.backend_service;
import com.npd.backend_service.PlateDtos.PlateBoxResult;
import com.npd.backend_service.PlateDtos.PythonDetection;
import com.npd.backend_service.PlateDtos.PythonVisionResponse;
import com.npd.backend_service.PlateDtos.ScanResult;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;
import com.npd.backend_service.PlateDtos;
import java.io.IOException;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Service
public class PlateDetectionService {
    //RestClient helps Java send HTTP requests to Python and receive its responses.
    private final RestClient restClient;
    private final PlateDetectionRepository repository;

    //RestClient.Builder is used to create and configure a RestClient object.
    public PlateDetectionService(RestClient.Builder restClientBuilder,
                                 @Value("${ml.service.url}") String mlServiceUrl,
                                 PlateDetectionRepository repository){
        this.restClient=restClientBuilder.baseUrl(mlServiceUrl).build();
        this.repository=repository;
    }
//    The overall process is:
//      1. Receive an image from the frontend.
//      2. Read the image's contents.
//      3. Prepare the image so Java can send it to Python.
//      4. Send it to Python.
//      5. Receive the detection results.
//      6. Process and store the results in your database.
//      7. Return a ScanResult.
    public ScanResult processFrame(MultipartFile file) throws IOException{
        //PART 1 & PART2
        byte imageBytes[]= file.getBytes();
        String originalFileName= file.getOriginalFilename();
        String filename=(originalFileName!=null && !originalFileName.isBlank())?originalFileName:"frame.jpg";

//        wrapping the imageBytes inside a ByteArrayResource
//        so that Spring's RestClient can use the image when sending it to Python.
        //PART3
        ByteArrayResource resource=new ByteArrayResource(imageBytes){
            @Override
          public String getFilename(){
              return filename;
          }
        };

        MultiValueMap<String,Object> body=new LinkedMultiValueMap<>();
        body.add("file",resource);

        //PART 4 & PART 5
        PythonVisionResponse visionResponse=restClient.post()
                .uri("/detect_plate")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(body)
                .retrieve()
//        This below line tells Java to take the response
//        received from Python and convert it into a PythonVisionResponse object.
                .body(PythonVisionResponse.class);

        if(visionResponse==null || visionResponse.detections()==null){
            return new ScanResult(0, 0, List.of());
        }

        //List for sending the received data to frontend
        List<PlateBoxResult> results=new ArrayList<>();
        LocalDateTime now=LocalDateTime.now();
        LocalDateTime coolDownCutoff=now.minusSeconds(15);

        for(PythonDetection det:visionResponse.detections()){
            String normalizedPlate = det.plateNumber() != null ? det.plateNumber().trim() : "";
            String originalPlate = det.rawText() != null ? det.rawText().trim() : "";

            double detConf = det.detectionConfidence()!=null?det.detectionConfidence():0.0;
            double ocrConf = det.ocrConfidence()!=null?det.ocrConfidence():0.0;
            boolean saved = false;

            if(!repository.existsRecently(normalizedPlate,coolDownCutoff,now)){
                // .save() is provided by JpaRepository (Spring Data JPA).
                repository.save(new PlateDetection(originalPlate,normalizedPlate,now));
                saved=true;
            }

            results.add(new PlateBoxResult(normalizedPlate,detConf,ocrConf,det.bbox(),saved));
        }
        return new ScanResult(visionResponse.imageWidth(),visionResponse.imageHeight(),results);
    }

    @Transactional(readOnly = true)
    public List<PlateDetection> getRecentDetection(){
        return repository.findRecent(PageRequest.of(0,50));
    }
}
