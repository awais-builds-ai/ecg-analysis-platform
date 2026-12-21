
"""
Implementation of a wavelet based delineator
(c) Muhammmad Awais Aslam (2017)
Center for Machine Vision and Signal Analysis
University of Oulu, Finland
"""

import numpy as np
from scipy.signal import savgol_filter

class delineator:

	def __init__(self, config = dict()):

		# Threshold Configuration 

		self.qrsThresholds = config.get('qrsThresholds',np.array([1,1,1,1.5,1]))
		self.ptThresholds = config.get('ptThresholds',np.array([0.02,0.25]))
		self.etaQrs = config.get('etaQrs',np.array([0.025,0.125]))
		self.etaT = config.get('etaT',np.array([0.25, 0.4]))
		self.etaP = config.get('etaP',np.array([0.5, 0.9]))
		self.qrsMaxDuration = config.get('qrsMaxDuration',30)
		self.tMinDuration = config.get('tMinDuration',30)
		self.tWaveOnset = config.get('tWaveOnset',50)
		self.tWaveOffset = config.get('tWaveOffset',180)
		self.pWaveOnset = config.get('pWaveOnset',-120)
		self.pWaveOffset = config.get('pWaveOffset',-30)

		self.offset = 31

		self.lastMaxIndex = 0
		self.lastMinIndex = 0
		self.lastZeroCIndex = 0
		self.qrsCount = 0
	
		self.markers = None

	def segmentSignal(self, signal):

		# Smooth Signal using Savitzky Golay Filter
		# Compute Redudant Discrete Wavelet Transform wavelet decomposition matrix on scale 1 to 5 (0-4)
		self.rdwt(self.smooth(signal)) 
		self.N = self.d.shape[1]

		self.computeRmsValue()

		self.epsQrs = self.qrsThresholds * self.rms
		self.epsPT = self.ptThresholds * self.rms[4]

		self.computeRmsValue()

		return self.extractWaveLocations()

	def smooth(self,signal):
		self.smoothedSignal = savgol_filter(signal, 31, 2)
		return self.smoothedSignal

	def rdwt(self, x):
		
		# Filter Coefficients

		overlap = 62 # Longest length of the filter
		L = x.shape[0]

		g1 = np.array([2,-2])
		g2 = np.hstack((2,np.zeros(1),-2))
		g4 = np.hstack((2,np.zeros(3),-2))
		g8 = np.hstack((2,np.zeros(7),-2))
		g16 = np.hstack((2,np.zeros(15), -2))

		h1 = np.array([0.1250, 0.3750, 0.3750, 0.1250])
		h2 = np.hstack((0.1250, np.zeros(1), 0.3750, np.zeros(1), 0.3750, np.zeros(1), 0.1250))
		h4 = np.hstack((0.1250, np.zeros(3), 0.3750, np.zeros(3), 0.3750, np.zeros(3), 0.1250))
		h8 = np.hstack((0.1250, np.zeros(7), 0.3750, np.zeros(7), 0.3750, np.zeros(7), 0.1250))

		q1 = g1
		q2 = np.convolve(h1, g2)
		q3 = np.convolve(np.convolve(h1,h2), g4)
		q4 = np.convolve(np.convolve(np.convolve(h1,h2),h4),g8)
		q5 = np.convolve(np.convolve(np.convolve(np.convolve(h1,h2),h4),h8),g16)

		yBuf = np.zeros(overlap)
		data = np.hstack((yBuf, x))
		
		N = data.shape[0]
		rd = np.zeros((5, N + 61))
		
		self.d = np.zeros((5,N))

		rd[0,:] = np.hstack((np.zeros(30), np.convolve(q1, data), np.zeros(30)))
		rd[1,:] = np.hstack((np.zeros(28), np.convolve(q2, data), np.zeros(28)))
		rd[2,:] = np.hstack((np.zeros(24), np.convolve(q3, data), np.zeros(24)))
		rd[3,:] = np.hstack((np.zeros(16), np.convolve(q4, data), np.zeros(16)))
		rd[4,:] = np.convolve(q5, data)

		# Buffer Implementation, TO do 

		self.d = rd[:, 62 : L + 62]

	# Compute RMS value for each scale of wavelet transform. 
	def computeRmsValue(self):
		
		d2 = np.power(self.d,2)
		self.rms = np.sqrt( (np.sum(d2, axis = 1) / self.N) )

	def findLocalExtrema(self,scale, offset, threshold, mode):

		#Filter positive or negative peak values depending on the mode by using sign difference command
		#print mode
		#print self.d[scale, offset : self.N]
		
		indices = np.where(np.sign(self.d[scale, offset : self.N]) == (-1 if mode == 'max' else 1))[0]
		if indices.shape[0] > 0 :
			
			peakSamples = self.d[ scale, offset : offset + indices[0]]  

			# Filter values below or above threshold depending on the function mode
			samplesCTH = peakSamples[np.where(peakSamples > threshold)] if mode == 'max' else peakSamples[np.where(peakSamples < -threshold)]

			# Filter local maximum or minimum extrema depending on the function mode
			locExtrema = np.argmax(samplesCTH) if mode == 'max' else np.argmin(samplesCTH)
			return [locExtrema + offset, offset + samplesCTH.shape[0] - 1]
		else:
			return [offset, offset + self.d[scale, offset : self.N].shape[0] - 1]
		


	def localSearch(self,scale,offset, threshold, mode):
		
		startIndex = max(0, offset - 5)
		endIndex = min(self.N, offset + 5)

		samples = self.d[scale,startIndex : endIndex]
		
		if mode == 'max':
			index = np.argmax(samples) + startIndex if max(samples) > threshold else 0		
		elif mode == 'min':
			index = np.argmin(samples) + startIndex if min(samples) < -threshold else 0
		
		return index

	def searchScales(self,scales, j, thresholds, mode):

		indices = np.zeros(len(scales))
		indices = np.append(indices, j)
		
		for scale in scales:
			indices[scale - 1] = self.localSearch(scale - 1, j, thresholds[scale - 1], mode)
			if indices[scale - 1] == 0:
				break
	 
		return indices


	def findZeroCrossing(self,scale, index, reverseOffset, deltaMax):

		samples = self.d[scale,int(index + reverseOffset) :int(index + deltaMax + 1)]

		if len(samples) != 0 :

			signState = np.sign(samples)
			indices = np.where(signState == -1 * signState[0])[0]
			
			if len(indices) != 0:
				index = index - 1 if abs(samples[indices[0] - 1]) <= abs(samples[indices[0]]) else index
				index = index + reverseOffset + indices[0]
			else:
				index = index + deltaMax 

		return index


	def findWave(self,scale, startIndex, endIndex, minDuration, startThreshold, endThreshold):

		waveMaxIndex = startIndex + np.argmax(self.d[scale,int(startIndex):int((endIndex - minDuration + 1))])
		waveMinIndex = waveMaxIndex + np.argmin(self.d[scale,int(waveMaxIndex):int((endIndex + 1))])

		wavePeak = self.findZeroCrossing(scale, waveMaxIndex, 0, waveMinIndex - waveMaxIndex)

		# Find Rising Slope Start
		indices = np.where( self.d[scale, int(startIndex) : int(waveMaxIndex + 1)] < startThreshold * self.d[scale,int(waveMaxIndex)])[0]
		waveStart = startIndex + indices[-1] if len(indices) != 0 else startIndex

		# Find Falling Slope End
		
		indices = np.where( self.d[scale, int(waveMinIndex) : int(endIndex + 1)] > endThreshold * self.d[scale,int(waveMinIndex)]) [0]
		waveEnd = waveMinIndex + indices[0] if len(indices) != 0 else endIndex

		return [waveStart, wavePeak, waveEnd]

	def extractWaveLocations(self):

		i = self.offset

		while i < self.N - 1:

			# Find Zero crossing at Scale 2^4
			if self.d[3,i] * self.d[3,i+1] <= 0 :
				
				self.lastZeroCIndex = self.findZeroCrossing(0, i, -3, 3)
				#print "Zero Crossing Found at ", lastZeroCIndex , " Scale4 Ref: ", i 

			elif self.d[3,i] > self.epsQrs[3]:
				#print "Scale 2^4 cross maximum threshold from above at ", i

				[j,i] = self.findLocalExtrema(3, i, self.epsQrs[3],'max')
				maxIndex = self.searchScales([3,2,1], j, self.epsQrs, 'max')
				
				if maxIndex[0] > 0:
					self.lastMaxIndex = maxIndex[0]
			
			elif self.d[3,i] < -self.epsQrs[3]:
				#print "Scale 2^4 cross minimum threshold from below at ", i
	
				[j,i] = self.findLocalExtrema(3, i, self.epsQrs[3],'min')
				minIndex = self.searchScales([3,2,1], j, self.epsQrs, 'min')

				if minIndex[0] > 0 :
					
					self.lastMinIndex = minIndex[0]

					if (self.lastMinIndex - self.lastMaxIndex <= self.qrsMaxDuration) and (self.lastMinIndex >= self.lastZeroCIndex) and (self.lastZeroCIndex >= self.lastMaxIndex):

						waveLocs = np.zeros((9,1))
						
						# Find QRS Wave
						[waveLocs[3],waveLocs[4], waveLocs[5]] = self.findWave(1,self.lastMaxIndex + self.pWaveOffset, min(self.lastMinIndex + self.tWaveOnset, self.N), 0, self.etaQrs[0], self.etaQrs[1])
						
						# Get R-Peak Location
						waveLocs[4] = self.lastZeroCIndex
						
						# Find T-Wave
						[waveLocs[6],waveLocs[7], waveLocs[8]] = self.findWave(4, self.lastMinIndex + self.tWaveOnset, self.lastMinIndex + self.tWaveOffset, self.tMinDuration, self.etaT[0], self.etaT[1]) if self.N - self.lastMinIndex > self.tWaveOffset else [self.N - 1,self.N - 1,self.N - 1]
	 
						# Find P-Wave 

						pStart = max( self.lastMaxIndex + self.pWaveOnset, self.markers[8,self.qrsCount - 1]) if self.qrsCount >= 1 else max(1, self.lastMaxIndex + self.pWaveOnset)
						pEnd = min(self.lastMaxIndex + self.pWaveOffset, waveLocs[6,0])

						[waveLocs[0],waveLocs[1], waveLocs[2]] = self.findWave(4, pStart, pEnd , 0, self.etaP[0], self.etaP[1]) if pStart < pEnd else [pStart, pStart, pStart]
						
						if self.d[4,int(waveLocs[0])] >= self.epsPT[0] and self.d[4,int(waveLocs[2])] <= self.epsPT[1] :
							I1 = max(int(waveLocs[1]) - 5, pStart)
							I2 = min(int(waveLocs[1]) + 5, pEnd)
							waveLocs[1] = self.findZeroCrossing(0, I1, 0, I2 - I1)
						else:
							[waveLocs[0],waveLocs[1], waveLocs[2]] = [pStart, pStart, pStart]
						
						self.markers = np.append(self.markers, waveLocs, axis = 1) if self.qrsCount >= 1 else waveLocs

						self.qrsCount = self.qrsCount + 1

						#print "QRS # ", self.qrsCount, " Detected"
						
						i = i + self.tWaveOnset

						if self.qrsCount == 1:
							#break
							pass

			i = i + 1

		return self.markers - self.offset
